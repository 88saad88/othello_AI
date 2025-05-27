
async function getMoveFromPythonAI(board, color) {
    const response = await fetch('/api/ia-move', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ board: board, color: color })
    });
    const data = await response.json();
    return [data.row, data.col];
}


console.log('Chargement du jeu Othello...');

class OthelloGame {
    constructor() {
        console.log('Initialisation du jeu...');
        // Initialisation des propriétés de base
        this.board = Array(8).fill().map(() => Array(8).fill(null));
        this.currentPlayer = 'black';
        this.moveHistory = [];
        this.gameMode = 'pvp';
        this.validMoves = new Set();
        this.isAIThinking = false;
        this.soundEnabled = true;
        
        // Initialisation des sons
        this.initializeSounds();
        
        // Initialisation du jeu
        this.initializeBoard();
        this.updateValidMoves(); 
        this.setupEventListeners();
        
        console.log('Jeu initialisé avec succès!');
    }

    initializeSounds() {
        // Créer des pools de sons pour permettre la lecture simultanée
        this.soundPools = {
            place: Array(3).fill().map(() => new Audio('/static/sounds/place.mp3')),
            flip: Array(3).fill().map(() => new Audio('/static/sounds/flip.mp3')),
            gameOver: [new Audio('/static/sounds/game-over.mp3')]
        };
        
        // Précharger tous les sons
        Object.values(this.soundPools).flat().forEach(sound => {
            sound.load();
        });
        
        // Initialiser le bouton de son
        const soundBtn = document.getElementById('sound-btn');
        soundBtn.addEventListener('click', () => this.toggleSound());
        
        console.log('Sons initialisés');
    }

    toggleSound() {
        this.soundEnabled = !this.soundEnabled;
        const soundBtn = document.getElementById('sound-btn');
        soundBtn.innerHTML = this.soundEnabled ? '🔊 Son' : '🔇 Son';
    }

    initializeBoard() {
        // Vider le plateau
        this.board = Array(8).fill().map(() => Array(8).fill(null));
        
        // Placer les 4 pièces initiales
        this.board[3][3] = 'white';
        this.board[3][4] = 'black';
        this.board[4][3] = 'black';
        this.board[4][4] = 'white';
        
        this.renderBoard();
        this.updateScores();
    }

    setupEventListeners() {
        // Boutons de mode de jeu
        document.querySelectorAll('.mode-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                document.querySelectorAll('.mode-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                this.gameMode = btn.id.replace('-btn', '');
                console.log("Game mode changed to:", this.gameMode);
                this.resetGame();
            });
        });

        // Boutons de contrôle
        document.getElementById('restart-btn').addEventListener('click', () => this.resetGame());
        document.getElementById('undo-btn').addEventListener('click', () => this.undoLastMove());
        document.getElementById('hint-btn').addEventListener('click', () => this.showHint());

        // Plateau de jeu
        const boardElement = document.getElementById('game-board');
        boardElement.addEventListener('click', (e) => {
            if (this.isAIThinking || this.isAITurn()) {
                console.log("Ce n'est pas le tour du joueur");
                return;
            }
            const cell = e.target.closest('.cell');
            if (!cell) return;
            
            const row = parseInt(cell.dataset.row);
            const col = parseInt(cell.dataset.col);
            
            if (this.isValidMove(row, col)) {
                this.executeMoveAndAnimate(row, col);
            }
        });
    }

    // Fonction utilitaire pour convertir les coordonnées affichées en indices du tableau
    convertDisplayToBoardCoords(row, col) {
        // Les coordonnées affichées commencent à 1, les indices du tableau à 0
        return {
            row: row - 1,
            col: col - 1
        };
    }

    // Fonction utilitaire pour convertir les indices du tableau en coordonnées affichées
    convertBoardToDisplayCoords(row, col) {
        // Les indices du tableau commencent à 0, les coordonnées affichées à 1
        return {
            row: row + 1,
            col: col + 1
        };
    }

    renderBoard() {
        const boardElement = document.getElementById('game-board');
        
        // Only create the board structure if it doesn't exist
        if (!boardElement.children.length) {
            // Create the initial board structure
            for (let row = 0; row < 8; row++) {
                for (let col = 0; col < 8; col++) {
                    const cell = document.createElement('div');
                    cell.className = 'cell';
                    cell.dataset.row = row;
                    cell.dataset.col = col;
                    boardElement.appendChild(cell);
                }
            }

            // Add coordinates if they don't exist
            if (!boardElement.parentElement.querySelector('.coordinates.letters')) {
                const lettersRow = document.createElement('div');
                lettersRow.className = 'coordinates letters';
                for (let i = 0; i < 8; i++) {
                    const letter = document.createElement('div');
                    letter.textContent = String.fromCharCode(65 + i);
                    lettersRow.appendChild(letter);
                }
                boardElement.parentElement.insertBefore(lettersRow, boardElement);

                const numbersLeft = document.createElement('div');
                numbersLeft.className = 'coordinates numbers left';
                for (let i = 0; i < 8; i++) {
                    const number = document.createElement('div');
                    number.textContent = (i + 1).toString();
                    numbersLeft.appendChild(number);
                }
                boardElement.parentElement.insertBefore(numbersLeft, boardElement);
            }
        }

        // Update only what's necessary
        const cells = boardElement.children;
        for (let row = 0; row < 8; row++) {
            for (let col = 0; col < 8; col++) {
                const cell = cells[row * 8 + col];
                const currentPiece = cell.querySelector('.piece');
                const boardPiece = this.board[row][col];
                const isValidMove = this.validMoves.has(`${row},${col}`);

                // Update valid move indicator
                if (isValidMove && !cell.classList.contains('valid-move')) {
                    cell.classList.add('valid-move');
                } else if (!isValidMove && cell.classList.contains('valid-move')) {
                    cell.classList.remove('valid-move');
                }

                // Update piece if needed
                if (boardPiece) {
                    if (!currentPiece) {
                        // Add new piece
                        const piece = document.createElement('div');
                        piece.className = `piece ${boardPiece}`;
                        cell.appendChild(piece);
                    } else if (currentPiece.className !== `piece ${boardPiece}`) {
                        // Update existing piece
                        currentPiece.className = `piece ${boardPiece}`;
                    }
                } else if (currentPiece) {
                    // Remove piece if it shouldn't be there
                    currentPiece.remove();
                }
            }
        }
    }

    updateValidMoves() {
        this.validMoves.clear();
        for (let row = 0; row < 8; row++) {
            for (let col = 0; col < 8; col++) {
                if (this.isValidMove(row, col)) {
                    this.validMoves.add(`${row},${col}`);
                }
            }
        }
    }

    isValidMove(row, col) {
        if (this.board[row][col] !== null) return false;

        const directions = [
            [-1, -1], [-1, 0], [-1, 1],
            [0, -1],           [0, 1],
            [1, -1],  [1, 0],  [1, 1]
        ];

        for (const [dx, dy] of directions) {
            let x = row + dx;
            let y = col + dy;
            let foundOpponent = false;
            let tempPieces = [];

            while (x >= 0 && x < 8 && y >= 0 && y < 8) {
                if (this.board[x][y] === null) break;
                if (this.board[x][y] === this.currentPlayer) {
                    if (foundOpponent) {
                        console.log(`Valid move found at ${row},${col} in direction ${dx},${dy}`);
                        return true;
                    }
                    break;
                }
                foundOpponent = true;
                tempPieces.push([x, y]);
                x += dx;
                y += dy;
            }
        }
        return false;
    }

    async executeMoveAndAnimate(row, col) {
        console.log(`Executing move at ${row},${col} for player ${this.currentPlayer}`);
        
        // Vérifier d'abord si le coup est valide
        if (!this.isValidMove(row, col)) {
            console.log("Coup invalide détecté");
            return;
        }

        // Sauvegarder l'état du plateau avant le coup
        const previousBoard = this.board.map(row => [...row]);
        
        // Obtenir les pièces à retourner
        const piecesToFlip = this.getPiecesToFlip(row, col);
        console.log("Pieces to flip:", piecesToFlip);
        
        if (piecesToFlip.length === 0) {
            console.log("Aucun pion à retourner pour ce coup");
            return;
        }

        // Vérifier que tous les pions à retourner existent
        for (const [r, c] of piecesToFlip) {
            if (this.board[r][c] === null) {
                console.log("Erreur: tentative de retourner un pion inexistant");
                return;
            }
        }

        // Placer la nouvelle pièce
        this.board[row][col] = this.currentPlayer;

        // Ajouter le coup à l'historique avec l'état précédent
        this.moveHistory.push({
            row,
            col,
            player: this.currentPlayer,
            flipped: piecesToFlip,
            board: previousBoard
        });

        // Mettre à jour l'affichage immédiatement pour la nouvelle pièce
        const cell = document.querySelector(`[data-row="${row}"][data-col="${col}"]`);
        if (cell) {
            const existingPiece = cell.querySelector('.piece');
            if (existingPiece) {
                existingPiece.remove();
            }
            const piece = document.createElement('div');
            piece.className = `piece ${this.currentPlayer} placing`;
            cell.appendChild(piece);
            this.playSound('place');

            // Retirer la classe placing après l'animation
            setTimeout(() => {
                piece.classList.remove('placing');
            }, 300);
        }

        // Retourner les pièces une par une
        for (const [r, c] of piecesToFlip) {
            const flipCell = document.querySelector(`[data-row="${r}"][data-col="${c}"]`);
            if (flipCell) {
                const flipPiece = flipCell.querySelector('.piece');
                if (flipPiece) {
                    // Ajouter la classe d'animation
                    flipPiece.classList.add('flipping');
                    this.playSound('flip');

                    // Attendre la fin de l'animation
                    await new Promise(resolve => {
                        setTimeout(() => {
                            // Mettre à jour le plateau
                            this.board[r][c] = this.currentPlayer;
                            // Mettre à jour l'affichage
                            flipPiece.className = `piece ${this.currentPlayer}`;
                            resolve();
                        }, 300);
                    });
                }
            }
        }

        // Vérifier que tous les pions ont été correctement retournés
        for (const [r, c] of piecesToFlip) {
            if (this.board[r][c] !== this.currentPlayer) {
                console.log("Erreur: un pion n'a pas été correctement retourné");
                // Restaurer l'état précédent
                this.board = previousBoard;
                this.moveHistory.pop();
                this.renderBoard();
                return;
            }
        }

        // Mettre à jour le joueur actuel et le plateau
        this.currentPlayer = this.currentPlayer === 'black' ? 'white' : 'black';
        this.updateValidMoves();
        this.updateScores();
        this.renderBoard();

        // Vérifier la fin de partie ou le tour de l'IA
        if (this.validMoves.size === 0) {
            this.currentPlayer = this.currentPlayer === 'black' ? 'white' : 'black';
            this.updateValidMoves();
            if (this.validMoves.size === 0) {
                this.showGameOver();
            } else {
                this.renderBoard();
            }
        } else if (this.gameMode.startsWith('ai-')) {
            // Si on est en mode IA et que c'est le tour des blancs
            if (this.currentPlayer === 'white') {
                this.updateValidMoves();
                // Attendre que toutes les animations soient terminées avant que l'IA joue
                await new Promise(resolve => setTimeout(resolve, 800));
                this.makeAIMove();
            }
        }
    }

    async makeAIMove() {
        if (this.isAIThinking) {
            console.log("AI is already thinking, skipping move");
            return;
        }
        this.isAIThinking = true;

        try {
            console.log("Tour de l'IA - Mode:", this.gameMode);
            console.log("Valid moves available:", Array.from(this.validMoves));
            
            // Vérifier que l'IA a des coups valides
            if (this.validMoves.size === 0) {
                console.log("L'IA n'a pas de coups valides");
                return;
            }

            let bestMove;
            const difficulty = this.gameMode.split('-')[1];
            console.log("Difficulté de l'IA:", difficulty);
            
            switch (difficulty) {
                case 'easy':
                    bestMove = this.getRandomMove();
                    break;
                case 'medium':
                    bestMove = this.getMediumAIMove();
                    break;
                case 'hard':
                    bestMove = this.getHardAIMove();
                    break;
                default:
                    bestMove = this.getRandomMove();
            }

            if (bestMove) {
                console.log("L'IA joue en", bestMove.row, bestMove.col);
                await this.executeMoveAndAnimate(bestMove.row, bestMove.col);
            } else {
                console.log("Aucun coup trouvé pour l'IA");
            }
        } catch (error) {
            console.error("Erreur lors du coup de l'IA:", error);
        } finally {
            this.isAIThinking = false;
        }
    }

    getRandomMove() {
        if (this.validMoves.size === 0) return null;
        const moves = Array.from(this.validMoves).map(move => {
            const [row, col] = move.split(',').map(Number);
            return { row, col };
        });
        return moves[Math.floor(Math.random() * moves.length)];
    }

    getMediumAIMove() {
        const moves = Array.from(this.validMoves).map(move => {
            const [row, col] = move.split(',').map(Number);
            return { 
                row, 
                col, 
                score: this.evaluateMoveMedium(row, col) 
            };
        });

        if (moves.length === 0) return null;

        // 80% du temps, choisir le meilleur coup
        if (Math.random() < 0.8) {
            return moves.reduce((best, move) => 
                move.score > best.score ? move : best
            , moves[0]);
        }
        // 20% du temps, coup aléatoire parmi les 3 meilleurs coups
        moves.sort((a, b) => b.score - a.score);
        const topMoves = moves.slice(0, Math.min(3, moves.length));
        return topMoves[Math.floor(Math.random() * topMoves.length)];
    }

    evaluateMoveMedium(row, col) {
        let score = 0;
        
        // Matrice de poids pour chaque position
        const weights = [
            [100, -20, 10, 5, 5, 10, -20, 100],
            [-20, -50, -2, -2, -2, -2, -50, -20],
            [10, -2, -1, -1, -1, -1, -2, 10],
            [5, -2, -1, -1, -1, -1, -2, 5],
            [5, -2, -1, -1, -1, -1, -2, 5],
            [10, -2, -1, -1, -1, -1, -2, 10],
            [-20, -50, -2, -2, -2, -2, -50, -20],
            [100, -20, 10, 5, 5, 10, -20, 100]
        ];

        // Bonus pour la position
        score += weights[row][col];

        // Nombre de pièces retournées
        const piecesToFlip = this.getPiecesToFlip(row, col);
        score += piecesToFlip.length * 10;

        // Bonus pour la mobilité (nombre de coups valides après ce coup)
        const tempBoard = this.board.map(row => [...row]);
        tempBoard[row][col] = this.currentPlayer;
        for (const [r, c] of piecesToFlip) {
            tempBoard[r][c] = this.currentPlayer;
        }
        const nextPlayer = this.currentPlayer === 'black' ? 'white' : 'black';
        const opponentMoves = this.getValidMovesForBoard(tempBoard, nextPlayer).length;
        score -= opponentMoves * 5;  // Pénaliser les coups qui donnent beaucoup d'options à l'adversaire

        return score;
    }

 // External AI Helpers
class Zobrist {
    constructor() {
        this.table = Array.from({ length: 8 }, () =>
            Array.from({ length: 8 }, () =>
                [this.rand32(), this.rand32()]
            )
        );
    }

    rand32() {
        return Math.floor(Math.random() * 0xFFFFFFFF);
    }

    hashBoard(board) {
        let hash = 0;
        for (let r = 0; r < 8; r++) {
            for (let c = 0; c < 8; c++) {
                if (board[r][c] === 'black') hash ^= this.table[r][c][0];
                else if (board[r][c] === 'white') hash ^= this.table[r][c][1];
            }
        }
        return hash >>> 0;
    }
}

class TranspositionTable {
    constructor() {
        this.table = new Map();
    }

    get(hash, depth, alpha, beta) {
        const entry = this.table.get(hash);
        if (!entry || entry.depth < depth) return null;

        if (entry.flag === 'EXACT') return entry.score;
        if (entry.flag === 'LOWERBOUND' && entry.score > alpha) alpha = entry.score;
        if (entry.flag === 'UPPERBOUND' && entry.score < beta) beta = entry.score;

        if (alpha >= beta) return entry.score;
        return null;
    }

    set(hash, score, depth, flag) {
        this.table.set(hash, { score, depth, flag });
    }
}

// Inside OthelloGame class:
getHardAIMove() {
    const tt = new TranspositionTable();
    const zobrist = new Zobrist();

    const moves = Array.from(this.validMoves).map(move => {
        const [row, col] = move.split(',').map(Number);
        return { row, col };
    });

    if (moves.length === 0) return null;

    const maxDepthBase = 6;
    const mobility = moves.length;
    const maxDepth = mobility <= 5 ? maxDepthBase + 2 : maxDepthBase;

    let bestMove = null;
    let bestScore = -Infinity;

    for (const move of moves) {
        const newBoard = this.makeMoveOnBoardCloned(this.board, move.row, move.col, this.currentPlayer);
        const hash = zobrist.hashBoard(newBoard);
        const score = -this.minimaxWithTT(newBoard, maxDepth - 1, -Infinity, Infinity, this.getOpponent(this.currentPlayer), tt, zobrist, hash);

        if (score > bestScore) {
            bestScore = score;
            bestMove = move;
        }
    }

    return bestMove;
},

makeMoveOnBoardCloned(board, row, col, player) {
    const newBoard = board.map(r => [...r]);
    const piecesToFlip = this.getPiecesToFlipForBoard(newBoard, row, col, player);
    newBoard[row][col] = player;
    for (const [r, c] of piecesToFlip) {
        newBoard[r][c] = player;
    }
    return newBoard;
},

evaluateBoardAdvanced(board, player) {
    const weights = this.getDynamicWeights(board);
    let score = 0;

    for (let r = 0; r < 8; r++) {
        for (let c = 0; c < 8; c++) {
            const cell = board[r][c];
            if (cell === player) score += weights[r][c];
            else if (cell === this.getOpponent(player)) score -= weights[r][c];
        }
    }

    const myMoves = this.getValidMovesForBoard(board, player).length;
    const oppMoves = this.getValidMovesForBoard(board, this.getOpponent(player)).length;
    score += (myMoves - oppMoves) * 10;

    const corners = [[0,0], [0,7], [7,0], [7,7]];
    for (const [r, c] of corners) {
        if (board[r][c] === player) score += 25;
        else if (board[r][c] === this.getOpponent(player)) score -= 25;
    }

    return score;
},

minimaxWithTT(board, depth, alpha, beta, player, tt, zobrist, hash) {
    if (depth === 0) return this.evaluateBoardAdvanced(board, player);

    const cached = tt.get(hash, depth, alpha, beta);
    if (cached !== null) return cached;

    const validMoves = this.getValidMovesForBoard(board, player);
    if (validMoves.length === 0) {
        const oppMoves = this.getValidMovesForBoard(board, this.getOpponent(player));
        if (oppMoves.length === 0) return this.evaluateBoardAdvanced(board, player);
        return -this.minimaxWithTT(board, depth - 1, -beta, -alpha, this.getOpponent(player), tt, zobrist, hash);
    }

    let value = -Infinity;
    for (const move of validMoves) {
        const newBoard = this.makeMoveOnBoardCloned(board, move.row, move.col, player);
        const newHash = zobrist.hashBoard(newBoard);
        const score = -this.minimaxWithTT(newBoard, depth - 1, -beta, -alpha, this.getOpponent(player), tt, zobrist, newHash);

        value = Math.max(value, score);
        alpha = Math.max(alpha, score);
        if (alpha >= beta) break;
    }

    let flag = 'EXACT';
    if (value <= alpha) flag = 'UPPERBOUND';
    else if (value >= beta) flag = 'LOWERBOUND';
    tt.set(hash, value, depth, flag);

    return value;
},

getOpponent(player) {
    return player === 'black' ? 'white' : 'black';
},

getDynamicWeights(board) {
    const opening = [
        [100, -20, 10, 5, 5, 10, -20, 100],
        [-20, -50, -2, -2, -2, -2, -50, -20],
        [10, -2, -1, -1, -1, -1, -2, 10],
        [5, -2, -1, -1, -1, -1, -2, 5],
        [5, -2, -1, -1, -1, -1, -2, 5],
        [10, -2, -1, -1, -1, -1, -2, 10],
        [-20, -50, -2, -2, -2, -2, -50, -20],
        [100, -20, 10, 5, 5, 10, -20, 100]
    ];

    const endgame = [
        [120, -30, 12, 6, 6, 12, -30, 120],
        [-30, -60, -4, -4, -4, -4, -60, -30],
        [12, -4, 2, 2, 2, 2, -4, 12],
        [6, -4, 2, 3, 3, 2, -4, 6],
        [6, -4, 2, 3, 3, 2, -4, 6],
        [12, -4, 2, 2, 2, 2, -4, 12],
        [-30, -60, -4, -4, -4, -4, -60, -30],
        [120, -30, 12, 6, 6, 12, -30, 120]
    ];

    const count = board.flat().filter(x => x !== null).length;
    const alpha = Math.max(0, Math.min(1, (count - 20) / (58 - 20)));
    const weights = [];
    for (let r = 0; r < 8; r++) {
        weights[r] = [];
        for (let c = 0; c < 8; c++) {
            weights[r][c] = opening[r][c] * (1 - alpha) + endgame[r][c] * alpha;
        }
    }
    return weights;
}


    getPiecesToFlip(row, col) {
        console.log(`Getting pieces to flip for move at ${row},${col}`);
        const piecesToFlip = [];
        const directions = [
            [-1, -1], [-1, 0], [-1, 1],
            [0, -1],           [0, 1],
            [1, -1],  [1, 0],  [1, 1]
        ];

        for (const [dx, dy] of directions) {
            let x = row + dx;
            let y = col + dy;
            const tempPieces = [];
            let foundOpponent = false;

            while (x >= 0 && x < 8 && y >= 0 && y < 8) {
                if (this.board[x][y] === null) {
                    break;
                }
                
                if (this.board[x][y] === this.currentPlayer) {
                    if (foundOpponent) {
                        console.log(`Found pieces to flip in direction ${dx},${dy}:`, tempPieces);
                        piecesToFlip.push(...tempPieces);
                    }
                    break;
                } else {
                    foundOpponent = true;
                    tempPieces.push([x, y]);
                }
                
                x += dx;
                y += dy;
            }
        }

        console.log("All pieces to flip:", piecesToFlip);
        return piecesToFlip;
    }

    updateScores() {
        let blackCount = 0;
        let whiteCount = 0;

        for (let row = 0; row < 8; row++) {
            for (let col = 0; col < 8; col++) {
                if (this.board[row][col] === 'black') blackCount++;
                if (this.board[row][col] === 'white') whiteCount++;
            }
        }

        document.getElementById('black-score').textContent = blackCount;
        document.getElementById('white-score').textContent = whiteCount;
        document.getElementById('current-player').textContent = 
            this.currentPlayer === 'black' ? 'Noir' : 'Blanc';
    }

    showGameOver() {
        const blackCount = this.countPieces('black');
        const whiteCount = this.countPieces('white');
        let message = '';

        if (blackCount > whiteCount) {
            message = `Noir gagne ${blackCount}-${whiteCount}`;
        } else if (whiteCount > blackCount) {
            message = `Blanc gagne ${whiteCount}-${blackCount}`;
        } else {
            message = `Égalité ${blackCount}-${blackCount}`;
        }

        this.playSound('gameOver');

        // Afficher la modale
        const modal = document.getElementById('game-over-modal');
        const messageElement = document.getElementById('game-over-message');
        messageElement.textContent = message;
        modal.style.display = 'flex';

        // Gestionnaires d'événements pour les boutons
        document.getElementById('new-game-modal-btn').onclick = () => {
            modal.style.display = 'none';
            this.resetGame();
        };

        document.getElementById('close-modal-btn').onclick = () => {
            modal.style.display = 'none';
        };
    }

    countPieces(color) {
        let count = 0;
        for (let row = 0; row < 8; row++) {
            for (let col = 0; col < 8; col++) {
                if (this.board[row][col] === color) count++;
            }
        }
        return count;
    }

    resetGame() {
        this.board = Array(8).fill().map(() => Array(8).fill(null));
        this.currentPlayer = 'black';
        this.moveHistory = [];
        this.initializeBoard();
        this.updateValidMoves();
        console.log("Jeu réinitialisé - Mode:", this.gameMode);
    }

    playSound(soundName) {
        if (!this.soundEnabled || !this.soundPools[soundName]) return;
        
        // Trouver un son disponible dans le pool
        const soundPool = this.soundPools[soundName];
        const availableSound = soundPool.find(sound => sound.paused || sound.ended);
        
        if (availableSound) {
            availableSound.currentTime = 0;
            availableSound.play().catch(error => {
                console.log(`Erreur lors de la lecture du son ${soundName}:`, error);
            });
        }
    }

    undoLastMove() {
        if (this.moveHistory.length === 0) return;
        
        // Trouver le dernier coup du joueur humain (noir)
        let lastHumanMove = null;
        for (let i = this.moveHistory.length - 1; i >= 0; i--) {
            if (this.moveHistory[i].player === 'black') {
                lastHumanMove = this.moveHistory[i];
                // Supprimer ce coup et tous les coups suivants (y compris les coups de l'IA)
                this.moveHistory = this.moveHistory.slice(0, i);
                break;
            }
        }
        
        if (!lastHumanMove) {
            console.log("Aucun coup humain à annuler");
            return;
        }

        // Restaurer l'état du plateau AVANT le coup humain
        this.board = lastHumanMove.board.map(row => [...row]);
        this.currentPlayer = 'black'; // Revenir au tour du joueur humain
        this.updateValidMoves();
        
        // Si le joueur n'a pas de coups valides, fin de partie
        if (this.validMoves.size === 0) {
            this.showGameOver();
            return;
        }
        
        this.updateScores();
        this.renderBoard();
    }

    showHint() {
        if (this.validMoves.size === 0) return;

        // Utiliser la logique de l'IA difficile pour la suggestion
        const bestMove = this.getHardAIMove();
        if (!bestMove) return;

        // Mettre en évidence le meilleur coup
        const cell = document.querySelector(`[data-row="${bestMove.row}"][data-col="${bestMove.col}"]`);
        if (cell) {
            cell.classList.add('hint');
            setTimeout(() => {
                cell.classList.remove('hint');
            }, 1500);
        }
    }

    negaScout(board, depth, alpha, beta, player) {
        if (depth === 0) {
            return this.evaluatePositionAdvanced(board, player);
        }

        const validMoves = this.getValidMovesForBoard(board, player);
        if (validMoves.length === 0) {
            if (this.getValidMovesForBoard(board, player === 'black' ? 'white' : 'black').length === 0) {
                return this.evaluatePositionAdvanced(board, player);
            }
            return -this.negaScout(board, depth, -beta, -alpha, player === 'black' ? 'white' : 'black');
        }

        let bestScore = -Infinity;
        let a = alpha;
        let b = beta;

        for (const move of validMoves) {
            const newBoard = board.map(row => [...row]);
            const piecesToFlip = this.getPiecesToFlipForBoard(newBoard, move.row, move.col, player);
            newBoard[move.row][move.col] = player;
            for (const [r, c] of piecesToFlip) {
                newBoard[r][c] = player;
            }

            const score = -this.negaScout(newBoard, depth - 1, -b, -a, player === 'black' ? 'white' : 'black');
            if (score > bestScore) {
                bestScore = score;
            }
            if (score > a) {
                a = score;
            }
            if (a >= beta) {
                return a;
            }
            b = a + 1;
        }

        return bestScore;
    }

    evaluatePositionAdvanced(board, player) {
        let score = 0;
        const opponent = player === 'black' ? 'white' : 'black';
        
        // Matrice de poids pour chaque position
        const weights = [
            [100, -20, 10, 5, 5, 10, -20, 100],
            [-20, -50, -2, -2, -2, -2, -50, -20],
            [10, -2, -1, -1, -1, -1, -2, 10],
            [5, -2, -1, -1, -1, -1, -2, 5],
            [5, -2, -1, -1, -1, -1, -2, 5],
            [10, -2, -1, -1, -1, -1, -2, 10],
            [-20, -50, -2, -2, -2, -2, -50, -20],
            [100, -20, 10, 5, 5, 10, -20, 100]
        ];

        // Évaluer chaque position
        for (let row = 0; row < 8; row++) {
            for (let col = 0; col < 8; col++) {
                if (board[row][col] === player) {
                    score += weights[row][col];
                } else if (board[row][col] === opponent) {
                    score -= weights[row][col];
                }
            }
        }

        // Bonus pour la mobilité (nombre de coups valides)
        const playerMoves = this.getValidMovesForBoard(board, player).length;
        const opponentMoves = this.getValidMovesForBoard(board, opponent).length;
        score += (playerMoves - opponentMoves) * 10;

        return score;
    }

    getValidMovesForBoard(board, player) {
        const moves = [];
        for (let row = 0; row < 8; row++) {
            for (let col = 0; col < 8; col++) {
                if (this.isValidMoveForBoard(board, row, col, player)) {
                    moves.push({ row, col });
                }
            }
        }
        return moves;
    }

    isValidMoveForBoard(board, row, col, player) {
        if (board[row][col] !== null) return false;

        const directions = [
            [-1, -1], [-1, 0], [-1, 1],
            [0, -1],           [0, 1],
            [1, -1],  [1, 0],  [1, 1]
        ];

        for (const [dx, dy] of directions) {
            let x = row + dx;
            let y = col + dy;
            let foundOpponent = false;

            while (x >= 0 && x < 8 && y >= 0 && y < 8) {
                if (board[x][y] === null) break;
                if (board[x][y] === player) {
                    if (foundOpponent) return true;
                    break;
                }
                foundOpponent = true;
                x += dx;
                y += dy;
            }
        }
        return false;
    }

    getPiecesToFlipForBoard(board, row, col, player) {
        const piecesToFlip = [];
        const directions = [
            [-1, -1], [-1, 0], [-1, 1],
            [0, -1],           [0, 1],
            [1, -1],  [1, 0],  [1, 1]
        ];

        for (const [dx, dy] of directions) {
            let x = row + dx;
            let y = col + dy;
            const tempPieces = [];

            while (x >= 0 && x < 8 && y >= 0 && y < 8) {
                if (board[x][y] === null) break;
                if (board[x][y] === player) {
                    piecesToFlip.push(...tempPieces);
                    break;
                }
                tempPieces.push([x, y]);
                x += dx;
                y += dy;
            }
        }
        return piecesToFlip;
    }

    logGameState() {
        console.log('État du jeu:', {
            currentPlayer: this.currentPlayer,
            gameMode: this.gameMode,
            isAIThinking: this.isAIThinking,
            validMoves: Array.from(this.validMoves),
            isAITurn: this.isAITurn()
        });
    }

    isAITurn() {
        return this.gameMode.startsWith('ai-') && this.currentPlayer === 'white';
    }
}

// Démarrer le jeu lorsque la page est chargée
document.addEventListener('DOMContentLoaded', () => {
    new OthelloGame();
});

// Gestion du thème
const themeBtn = document.getElementById('theme-btn');
let themeState = 'light'; // 'light', 'dark', ou 'custom'

function toggleTheme() {
    switch(themeState) {
        case 'light':
            themeState = 'dark';
            document.body.setAttribute('data-theme', 'dark');
            themeBtn.textContent = '🌙 Thème';
            break;
        case 'dark':
            themeState = 'custom';
            document.body.setAttribute('data-theme', 'custom');
            themeBtn.textContent = '🎨 Thème';
            break;
        case 'custom':
            themeState = 'light';
            document.body.setAttribute('data-theme', 'light');
            themeBtn.textContent = '☀️ Thème';
            break;
    }
}

themeBtn.addEventListener('click', toggleTheme); 
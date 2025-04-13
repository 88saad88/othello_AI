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
            if (this.isAIThinking) return;
            const cell = e.target.closest('.cell');
            if (!cell) return;
            
            const row = parseInt(cell.dataset.row);
            const col = parseInt(cell.dataset.col);
            
            if (this.isValidMove(row, col)) {
                this.executeMoveAndAnimate(row, col);
            }
        });
    }

    renderBoard() {
        const boardElement = document.getElementById('game-board');
        boardElement.innerHTML = '';

        // Supprimer les anciennes lignes de lettres s'il y en a
        const oldLetters = boardElement.parentElement.querySelector('.coordinates.letters');
        if (oldLetters) {
            oldLetters.remove();
        }

        // Ajouter les lettres des colonnes
        const lettersRow = document.createElement('div');
        lettersRow.className = 'coordinates letters';
        for (let i = 0; i < 8; i++) {
            const letter = document.createElement('div');
            letter.textContent = String.fromCharCode(65 + i); // A, B, C, ..., H
            lettersRow.appendChild(letter);
        }
        boardElement.parentElement.insertBefore(lettersRow, boardElement);

        // Ajouter les chiffres des lignes (uniquement à gauche)
        const numbersLeft = document.createElement('div');
        numbersLeft.className = 'coordinates numbers left';

        for (let i = 0; i < 8; i++) {
            const number = document.createElement('div');
            number.textContent = (i + 1).toString();
            numbersLeft.appendChild(number);
        }

        boardElement.parentElement.insertBefore(numbersLeft, boardElement);

        // Créer la grille 8x8
        for (let row = 0; row < 8; row++) {
            for (let col = 0; col < 8; col++) {
                const cell = document.createElement('div');
                cell.className = 'cell';
                cell.dataset.row = row;
                cell.dataset.col = col;

                // Ajouter la classe valid-move si le coup est valide
                if (this.validMoves.has(`${row},${col}`)) {
                    cell.classList.add('valid-move');
                }

                // Ajouter une pièce si elle existe
                if (this.board[row][col]) {
                    const piece = document.createElement('div');
                    piece.className = `piece ${this.board[row][col]}`;
                    cell.appendChild(piece);
                }

                boardElement.appendChild(cell);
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

            while (x >= 0 && x < 8 && y >= 0 && y < 8) {
                if (this.board[x][y] === null) break;
                if (this.board[x][y] === this.currentPlayer) {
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

    async executeMoveAndAnimate(row, col) {
        const piecesToFlip = this.getPiecesToFlip(row, col);
        this.board[row][col] = this.currentPlayer;

        // Ajouter le coup à l'historique
        this.moveHistory.push({
            row,
            col,
            player: this.currentPlayer,
            flipped: piecesToFlip,
            board: this.board.map(row => [...row])
        });

        // Animation de pose de la pièce
        const cell = document.querySelector(`[data-row="${row}"][data-col="${col}"]`);
        const piece = document.createElement('div');
        piece.className = `piece ${this.currentPlayer} placing`;
        cell.appendChild(piece);
        this.playSound('place');

        // Retirer la classe placing après l'animation
        setTimeout(() => {
            piece.classList.remove('placing');
        }, 300); // 300ms = durée de l'animation

        // Animation de retournement des pièces
        for (const [r, c] of piecesToFlip) {
            await this.flipPiece(r, c);
        }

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
        } else if (this.gameMode !== 'pvp' && this.currentPlayer === 'white') {
            // C'est le tour de l'IA
            setTimeout(() => this.makeAIMove(), 500);
        }
    }

    async makeAIMove() {
        if (this.isAIThinking) return;
        this.isAIThinking = true;

        try {
            let bestMove;
            const difficulty = this.gameMode.split('-')[1];
            
            switch (difficulty) {
                case 'easy':
                    bestMove = this.getRandomMove();
                    break;
                case 'medium':
                    // Utiliser l'ancienne IA difficile pour le niveau moyen
                    bestMove = this.getMediumAIMove();
                    break;
                case 'hard':
                    // Utiliser la nouvelle IA NegaScout
                    bestMove = this.getHardAIMove();
                    break;
                default:
                    bestMove = this.getRandomMove();
            }

            if (bestMove) {
                await this.executeMoveAndAnimate(bestMove.row, bestMove.col);
            }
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
            return { row, col, score: this.evaluateMove(row, col) };
        });

        if (moves.length === 0) return null;

        // 70% du temps, choisir le meilleur coup
        if (Math.random() < 0.7) {
            return moves.reduce((best, move) => 
                move.score > best.score ? move : best
            , moves[0]);
        }
        // 30% du temps, coup aléatoire
        return moves[Math.floor(Math.random() * moves.length)];
    }

    getHardAIMove() {
        const depth = 5; // Profondeur de recherche pour l'IA difficile
        let bestMove = null;
        let bestScore = -Infinity;
        const alpha = -Infinity;
        const beta = Infinity;

        // Pour chaque coup possible
        for (const move of this.validMoves) {
            const [row, col] = move.split(',').map(Number);
            
            // Simuler le coup
            const boardCopy = this.board.map(row => [...row]);
            const flipped = this.getPiecesToFlip(row, col);
            boardCopy[row][col] = 'white';
            flipped.forEach(([r, c]) => boardCopy[r][c] = 'white');
            
            // Évaluer le coup avec NegaScout
            const score = -this.negaScout(boardCopy, depth - 1, -beta, -alpha, 'black');
            
            if (score > bestScore) {
                bestScore = score;
                bestMove = { row, col };
            }
        }

        return bestMove;
    }

    negaScout(board, depth, alpha, beta, player) {
        // Conditions de fin
        if (depth === 0) {
            return this.evaluatePositionAdvanced(board, player);
        }

        const moves = this.getValidMovesForBoard(board, player);
        if (moves.length === 0) {
            const oppositePlayer = player === 'black' ? 'white' : 'black';
            const oppMoves = this.getValidMovesForBoard(board, oppositePlayer);
            if (oppMoves.length === 0) {
                // Fin de partie
                return this.evaluatePositionAdvanced(board, player);
            }
            // Passer son tour
            return -this.negaScout(board, depth - 1, -beta, -alpha, oppositePlayer);
        }

        let score = -Infinity;
        let n = beta;

        for (let i = 0; i < moves.length; i++) {
            const [row, col] = moves[i];
            const boardCopy = board.map(row => [...row]);
            const flipped = this.getPiecesToFlipForBoard(boardCopy, row, col, player);
            boardCopy[row][col] = player;
            flipped.forEach(([r, c]) => boardCopy[r][c] = player);

            let currentScore;
            if (i === 0) {
                currentScore = -this.negaScout(boardCopy, depth - 1, -beta, -alpha, player === 'black' ? 'white' : 'black');
            } else {
                // Recherche avec fenêtre nulle
                currentScore = -this.negaScout(boardCopy, depth - 1, -n, -alpha, player === 'black' ? 'white' : 'black');
                if (alpha < currentScore && currentScore < beta && i > 0) {
                    // Re-recherche si la fenêtre nulle a échoué
                    currentScore = -this.negaScout(boardCopy, depth - 1, -beta, -alpha, player === 'black' ? 'white' : 'black');
                }
            }

            score = Math.max(score, currentScore);
            alpha = Math.max(alpha, score);
            if (alpha >= beta) break;
            n = alpha + 1;
        }

        return score;
    }

    evaluatePositionAdvanced(board, player) {
        const weights = [
            [100, -20, 10, 5, 5, 10, -20, 100],
            [-20, -50, -2, -2, -2, -2, -50, -20],
            [10, -2, 8, 1, 1, 8, -2, 10],
            [5, -2, 1, 2, 2, 1, -2, 5],
            [5, -2, 1, 2, 2, 1, -2, 5],
            [10, -2, 8, 1, 1, 8, -2, 10],
            [-20, -50, -2, -2, -2, -2, -50, -20],
            [100, -20, 10, 5, 5, 10, -20, 100]
        ];

        let score = 0;
        const oppositePlayer = player === 'black' ? 'white' : 'black';

        // Évaluation basée sur la position
        for (let row = 0; row < 8; row++) {
            for (let col = 0; col < 8; col++) {
                if (board[row][col] === player) {
                    score += weights[row][col];
                } else if (board[row][col] === oppositePlayer) {
                    score -= weights[row][col];
                }
            }
        }

        // Mobilité (nombre de coups possibles)
        const playerMoves = this.getValidMovesForBoard(board, player).length;
        const oppMoves = this.getValidMovesForBoard(board, oppositePlayer).length;
        score += 5 * (playerMoves - oppMoves);

        return score;
    }

    getPiecesToFlip(row, col) {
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
                if (this.board[x][y] === null) break;
                if (this.board[x][y] === this.currentPlayer) {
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

    async flipPiece(row, col) {
        return new Promise(resolve => {
            const cell = document.querySelector(`[data-row="${row}"][data-col="${col}"]`);
            const piece = cell.querySelector('.piece');
            
            piece.classList.add('flipping');
            this.board[row][col] = this.currentPlayer;
            this.playSound('flip');

            setTimeout(() => {
                piece.className = `piece ${this.currentPlayer}`;
                resolve();
            }, 300);
        });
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
            message = `Partie terminée ! Noir gagne ${blackCount}-${whiteCount}`;
        } else if (whiteCount > blackCount) {
            message = `Partie terminée ! Blanc gagne ${whiteCount}-${blackCount}`;
        } else {
            message = `Partie terminée ! Égalité ${blackCount}-${whiteCount}`;
        }

        this.playSound('gameOver');

        setTimeout(() => {
            alert(message);
        }, 500);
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
        
        const lastMove = this.moveHistory.pop();
        this.board = lastMove.board.map(row => [...row]);
        this.currentPlayer = lastMove.player;
        this.updateValidMoves();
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

    getValidMovesForBoard(board, player) {
        const validMoves = [];
        for (let row = 0; row < 8; row++) {
            for (let col = 0; col < 8; col++) {
                if (board[row][col] === null && this.isValidMoveForBoard(board, row, col, player)) {
                    validMoves.push([row, col]);
                }
            }
        }
        return validMoves;
    }

    isValidMoveForBoard(board, row, col, player) {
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
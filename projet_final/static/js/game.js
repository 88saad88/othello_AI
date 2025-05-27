console.log('Chargement du jeu Othello...');

class OthelloGame {
    constructor() {
        console.log('Initialisation du jeu...');
        // Initialisation des propriétés de base
        this.board = Array(8).fill().map(() => Array(8).fill(null));
        this.currentPlayer = 'black';
        this.moveHistory = [];
        this.gameMode = 'pvp'; // Default to PvP
        this.mainMode = 'solo'; // Default to solo mode
        this.validMoves = new Set();
        this.isAIThinking = false;
        this.soundEnabled = true;
        
        // Get references to status elements
        this.playerRoleElement = document.getElementById('player-role');
        this.gameStatusMessageElement = document.getElementById('game-status-message');
        this.initGameButton = document.getElementById('init-game-btn');
        this.currentPlayerElement = document.getElementById('current-player');
        this.soloModesDiv = document.getElementById('solo-modes');
        this.onlineModesDiv = document.getElementById('online-modes');

        // Initialisation des sons
        this.initializeSounds();
        
        // Initialisation du jeu
        this.initializeBoard();
        this.updateValidMoves(); 
        this.setupEventListeners();
        
        // Initialize NetworkManager and setup handlers
        this.networkManager = new NetworkManager();
        this.setupNetworkHandlers();

        console.log('Jeu initialisé avec succès!');
        this.gameStatusMessageElement.textContent = "Select game mode to start...";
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
        // Main mode selection
        document.getElementById('solo-mode-btn').addEventListener('click', () => {
            this.setMainMode('solo');
        });
        document.getElementById('online-mode-btn').addEventListener('click', () => {
            this.setMainMode('online');
        });

        // Solo mode buttons
        document.querySelectorAll('#solo-modes .mode-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                document.querySelectorAll('#solo-modes .mode-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                this.gameMode = btn.id.replace('-btn', '');
                console.log("Game mode changed to:", this.gameMode);
                this.resetGame();
                
                // Si on est en mode IA, s'assurer que c'est le tour du joueur humain
                if (this.gameMode.startsWith('ai-')) {
                    this.currentPlayer = 'black';
                    document.getElementById('current-player').textContent = 'Black';
                    this.updateValidMoves();
                }
            });
        });

        // Online mode buttons
        document.querySelectorAll('#online-modes .mode-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                document.querySelectorAll('#online-modes .mode-btn').forEach(b => b.classList.remove('active'));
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
        document.getElementById('resign-btn').addEventListener('click', () => this.handleResign());

        // Plateau de jeu
        const boardElement = document.getElementById('game-board');
        boardElement.addEventListener('click', (e) => this.handleCellClick(e));
    }

    setMainMode(mode) {
        this.mainMode = mode;
        document.querySelectorAll('.main-mode-btn').forEach(btn => btn.classList.remove('active'));
        document.getElementById(`${mode}-mode-btn`).classList.add('active');
        
        // Show/hide appropriate mode buttons
        this.soloModesDiv.style.display = mode === 'solo' ? 'block' : 'none';
        this.onlineModesDiv.style.display = mode === 'online' ? 'block' : 'none';
        
        // Reset game state
        this.resetGame();
        
        // Update network connection
        if (mode === 'online') {
            this.networkManager.connect();
            this.gameStatusMessageElement.textContent = "Connecting to server...";
            this.initGameButton.style.display = 'none'; // Hide init button until role is assigned
        } else {
            this.networkManager.disconnect();
            this.gameStatusMessageElement.textContent = "Solo mode active";
            this.initGameButton.style.display = 'none';
        }

        // Forcer la mise à jour du mode de jeu si on est en mode solo
        if (mode === 'solo') {
            const activeModeBtn = document.querySelector('#solo-modes .mode-btn.active');
            if (activeModeBtn) {
                this.gameMode = activeModeBtn.id.replace('-btn', '');
                console.log("Game mode set to:", this.gameMode);
            }
        }
    }

    // Handles clicks on the game board cells
    async handleCellClick(e) {
        if (this.isAIThinking) {
            console.log("AI is thinking, please wait.");
            return;
        }

        const cell = e.target.closest('.cell');
        if (!cell) return;
        
        const row = parseInt(cell.dataset.row);
        const col = parseInt(cell.dataset.col);
        
        if (!this.isValidMove(row, col)) {
            console.log("Invalid move");
            return;
        }

        // Gestion du mode multijoueur
        if (this.mainMode === 'online') {
            if (!this.networkManager.isConnected) {
                console.log("Not connected to server.");
                return;
            }

            const localPlayerColor = this.networkManager.role === 'P1' ? 'black' : 'white';
            if (this.currentPlayer === localPlayerColor) {
                const move = String.fromCharCode(65 + col) + (row + 1).toString();
                const playerProtocol = this.currentPlayer === 'black' ? 'B' : 'W';
                console.log("Sending move from click:", move, playerProtocol);
                this.networkManager.sendMove(move, playerProtocol);
            } else {
                console.log("It's not your turn.");
                return;
            }
        }

        // Exécution du coup
        await this.executeMoveAndAnimate(row, col);
        
        // Mise à jour du joueur courant
        this.currentPlayer = this.currentPlayer === 'black' ? 'white' : 'black';
        document.getElementById('current-player').textContent =
            this.currentPlayer === 'black' ? 'Black' : 'White';
        
        this.updateValidMoves();
        
        // Vérification des coups valides
        if (this.validMoves.size === 0) {
            this.currentPlayer = this.currentPlayer === 'black' ? 'white' : 'black';
            this.updateValidMoves();
            if (this.validMoves.size === 0) {
                console.log("Game over: No valid moves for either player.");
                this.currentPlayer = this.currentPlayer === 'black' ? 'white' : 'black';
                this.showGameOver();
            } else {
                document.getElementById('current-player').textContent =
                    this.currentPlayer === 'black' ? 'Black' : 'White';
            }
        }

        // Gestion du tour de l'IA en mode solo
        if (this.mainMode === 'solo' && this.gameMode.startsWith('ai-')) {
            console.log("Checking for AI turn after human move:");
            console.log("mainMode:", this.mainMode);
            console.log("gameMode:", this.gameMode);
            console.log("currentPlayer:", this.currentPlayer);

            if (this.isAITurn()) {
                console.log("It is AI's turn, attempting to make AI move...");
                setTimeout(() => {
                    this.makeAIMove();
                }, 500);
            }
        }
    }

    handleResign() {
         if (this.gameMode === 'pvp' && this.networkManager.isConnected) {
             console.log("Sending resign message...");
             this.networkManager.sendResign();
         } else {
             console.log("Resign only available in connected PvP mode.");
         }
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
                if (isValidMove) {
                    cell.classList.add('valid-move');
                } else {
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
        console.log("Valid moves updated:", Array.from(this.validMoves));
        this.renderBoard(); // Force re-render to update valid moves display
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
                    if (foundOpponent) {
                        return true;
                    }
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
        console.log(`Executing move at ${row},${col} for player ${this.currentPlayer}`);
        
        // Check if move is valid
        if (!this.isValidMove(row, col)) {
            console.log("Invalid move detected during execution");
            return;
        }

        // Save board state before move
        const previousBoard = this.board.map(row => [...row]);
        
        // Get pieces to flip
        const piecesToFlip = this.getPiecesToFlip(row, col);
        
        // Place the new piece
        this.board[row][col] = this.currentPlayer;
        this.renderBoard();
        
        // Play place sound
        if (this.soundEnabled) {
            this.playSound('place');
        }

        // Animate the flips
        for (const [r, c] of piecesToFlip) {
            const flipCell = document.querySelector(`[data-row="${r}"][data-col="${c}"]`);
            if (flipCell) {
                const flipPiece = flipCell.querySelector('.piece');
                if (flipPiece) {
                    flipPiece.classList.add('flipping');
                    this.playSound('flip');

                    await new Promise(resolve => {
                        setTimeout(() => {
                            this.board[r][c] = this.currentPlayer;
                            flipPiece.className = `piece ${this.currentPlayer}`;
                            flipPiece.classList.remove('flipping');
                            resolve();
                        }, 300);
                    });
                }
            }
        }

        // Update the display
        this.renderBoard();
        this.updateScores();
        
        // Save move to history
        this.moveHistory.push({
            row,
            col,
            player: this.currentPlayer,
            previousBoard,
            piecesFlipped: piecesToFlip
        });
    }

    async makeAIMove() {
        console.log("makeAIMove started.");
        if (!this.isAITurn()) {
            console.log("makeAIMove called but not AI's turn, current player:", this.currentPlayer);
            return;
        }

        try {
            console.log("Tour de l'IA - Mode:", this.gameMode);
            this.isAIThinking = true;
            
            // Vérifier que l'IA a des coups valides
            const currentValidMoves = this.getValidMovesForBoard(this.board, this.currentPlayer);
            if (currentValidMoves.length === 0) {
                console.log("L'IA n'a pas de coups valides");
                // Check if game is over if AI has no valid moves
                this.currentPlayer = 'black'; // Temporarily switch to human player
                const opponentValidMoves = this.getValidMovesForBoard(this.board, this.currentPlayer);
                
                if (opponentValidMoves.length === 0) {
                    console.log("Human player also has no valid moves. Game Over.");
                    this.currentPlayer = 'white'; 
                    this.showGameOver();
                } else {
                    console.log("AI has no moves, but human player does. Passing turn back to human.");
                    document.getElementById('current-player').textContent = 'Black';
                    this.updateValidMoves();
                }
                return;
            }

            let bestMove;
            const difficulty = this.gameMode.split('-')[1];
            console.log("Difficulté de l'IA:", difficulty);
            
            // Calculer le coup de l'IA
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
                console.log("L'IA a choisi son coup:", bestMove.row, bestMove.col);
                await this.executeMoveAndAnimate(bestMove.row, bestMove.col);
                this.currentPlayer = 'black';
                document.getElementById('current-player').textContent = 'Black';
                this.updateValidMoves();
            } else {
                console.log("Aucun coup trouvé pour l'IA");
                if (currentValidMoves.length > 0) {
                    console.log("Falling back to random move.");
                    bestMove = currentValidMoves[Math.floor(Math.random() * currentValidMoves.length)];
                    await this.executeMoveAndAnimate(bestMove.row, bestMove.col);
                    this.currentPlayer = 'black';
                    document.getElementById('current-player').textContent = 'Black';
                    this.updateValidMoves();
                }
            }
        } catch (error) {
            console.error("Erreur interne lors du calcul ou de l'exécution du coup de l'IA:", error);
        } finally {
            this.isAIThinking = false;
            console.log("makeAIMove finished.");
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

    getHardAIMove() {
        const moves = Array.from(this.validMoves).map(move => {
            const [row, col] = move.split(',').map(Number);
            return { row, col, score: this.evaluateMoveHard(row, col) };
        });

        if (moves.length === 0) return null;

        // Toujours choisir le meilleur coup
        return moves.reduce((best, move) => 
            move.score > best.score ? move : best
        , moves[0]);
    }

    evaluateMoveHard(row, col) {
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

        // Évaluer la stabilité des pièces
        const tempBoard = this.board.map(row => [...row]);
        tempBoard[row][col] = this.currentPlayer;
        for (const [r, c] of piecesToFlip) {
            tempBoard[r][c] = this.currentPlayer;
        }

        // Évaluer la mobilité future
        const nextPlayer = this.currentPlayer === 'black' ? 'white' : 'black';
        const opponentMoves = this.getValidMovesForBoard(tempBoard, nextPlayer).length;
        const myMoves = this.getValidMovesForBoard(tempBoard, this.currentPlayer).length;
        
        // Pénaliser les coups qui donnent beaucoup d'options à l'adversaire
        score -= opponentMoves * 8;
        // Bonus pour les coups qui donnent plus d'options au joueur
        score += myMoves * 5;

        // Bonus pour les coins (positions stratégiques)
        if ((row === 0 || row === 7) && (col === 0 || col === 7)) {
            score += 100;
        }

        // Malus pour les cases adjacentes aux coins
        if ((row === 0 || row === 1 || row === 6 || row === 7) &&
            (col === 0 || col === 1 || col === 6 || col === 7)) {
            if (!((row === 0 || row === 7) && (col === 0 || col === 7))) {
                score -= 50;
            }
        }

        // Bonus pour les bords
        if (row === 0 || row === 7 || col === 0 || col === 7) {
            score += 20;
        }

        return score;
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
        
        // S'assurer que le joueur humain commence en mode IA
        if (this.mainMode === 'solo' && this.gameMode.startsWith('ai-')) {
            this.currentPlayer = 'black';
            document.getElementById('current-player').textContent = 'Black';
        }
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
        
        // En mode solo, on annule le dernier coup de l'IA et le dernier coup du joueur
        if (this.mainMode === 'solo' && this.gameMode.startsWith('ai-')) {
            // Vérifier si le dernier coup est celui de l'IA
            const lastMove = this.moveHistory[this.moveHistory.length - 1];
            if (lastMove.player === 'white') {
                // Annuler le coup de l'IA
                this.moveHistory.pop();
                // Annuler le coup du joueur
                if (this.moveHistory.length > 0) {
                    const playerMove = this.moveHistory.pop();
                    this.board = playerMove.previousBoard.map(row => [...row]);
                }
            } else {
                // Si le dernier coup est celui du joueur, on l'annule simplement
                const playerMove = this.moveHistory.pop();
                this.board = playerMove.previousBoard.map(row => [...row]);
            }
        } else {
            // Pour les autres modes, on annule simplement le dernier coup
            const lastMove = this.moveHistory.pop();
            this.board = lastMove.previousBoard.map(row => [...row]);
        }

        // Mettre à jour l'état du jeu
        this.currentPlayer = 'black'; // Revenir au tour du joueur humain
        document.getElementById('current-player').textContent = 'Black';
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
        console.log("Checking AI turn conditions:");
        console.log("mainMode:", this.mainMode);
        console.log("gameMode:", this.gameMode);
        console.log("currentPlayer:", this.currentPlayer);
        console.log("isAIThinking:", this.isAIThinking);

        // Vérifie si on est en mode solo
        if (this.mainMode !== 'solo') {
            console.log("Not AI turn: not in solo mode");
            return false;
        }

        // Vérifie si on est en mode IA
        if (!this.gameMode.startsWith('ai-')) {
            console.log("Not AI turn: not in AI mode");
            return false;
        }

        // Vérifie si c'est le tour des blancs (IA)
        if (this.currentPlayer !== 'white') {
            console.log("Not AI turn: not white's turn");
            return false;
        }

        // Vérifie si l'IA n'est pas déjà en train de réfléchir
        if (this.isAIThinking) {
            console.log("Not AI turn: AI is already thinking");
            return false;
        }

        // Vérifie s'il y a des coups valides pour l'IA
        const validMoves = this.getValidMovesForBoard(this.board, this.currentPlayer);
        if (validMoves.length === 0) {
            console.log("Not AI turn: no valid moves for AI");
            return false;
        }

        console.log("It is AI's turn!");
        return true;
    }

    setupNetworkHandlers() {
        this.networkManager.onRoleAssigned = (role) => {
            this.networkManager.log(`Role assigned: ${role}`, 'info');
            this.networkManager.role = role;
            this.playerRoleElement.textContent = `You are ${role}`;
            if (role === 'P2') {
                this.initGameButton.style.display = 'block';
                this.gameStatusMessageElement.textContent = "You are P2. Click 'Initiate Game' when ready.";
            } else {
                this.gameStatusMessageElement.textContent = "You are P1. Waiting for P2 to initiate game...";
            }
        };

        this.networkManager.onGameInitiated = () => {
            if (this.networkManager.role === 'P1') {
                this.networkManager.log('Game initiated by P2. Starting game...', 'info');
                this.gameStatusMessageElement.textContent = "Game started! Your turn (Black).";
                this.initGameButton.style.display = 'none';
                this.resetGame();
            } else if (this.networkManager.role === 'P2') {
                this.networkManager.log('Game initiated. Waiting for P1\'s first move...', 'info');
                this.gameStatusMessageElement.textContent = "Game started! Waiting for P1's first move.";
            }
        };

        // Add event listener for the Initiate Game button
        this.initGameButton.addEventListener('click', () => {
            if (this.networkManager.role === 'P2' && this.networkManager.isConnected) {
                this.networkManager.sendInitGame();
                this.initGameButton.style.display = 'none';
                this.gameStatusMessageElement.textContent = "You initiated the game. Waiting for P1's first move.";
            } else {
                this.networkManager.log('Attempted to initiate game as P1 or while disconnected.', 'warning');
            }
        });

        this.networkManager.onMoveReceived = (move, player) => {
            this.networkManager.log(`Move received: ${move} by ${player}`, 'received');
            // Convert chess notation (e.g., "C2") to array coordinates
            const col = move.charCodeAt(0) - 65; // A=0, B=1, etc.
            const row = parseInt(move[1]) - 1;   // 1=0, 2=1, etc.

            // Convert B/W to black/white for game logic
            const color = player === 'W' ? 'white' : 'black';

            // Check if the received move is valid for the *current* player in the game logic
            // This is a safeguard, the server should ideally validate moves first.
             if (color === this.currentPlayer && this.isValidMove(row, col)) {
                this.executeMoveAndAnimate(row, col);
                 this.gameStatusMessageElement.textContent = `Opponent played ${move}. Your turn (${this.currentPlayer === 'black' ? 'Black' : 'White'}).`;
            } else {
                this.networkManager.log(`Received invalid move for current state: ${move} by ${player}. Expected ${this.currentPlayer}`, 'error');
                // Depending on protocol, might send a -3 back or rely on server to handle.
                 // For now, just log and ignore the move.
                 this.networkManager.sendError(-3, move, player); // Inform opponent of illegal move
            }
        };

        this.networkManager.onGameEnd = (winner) => {
            this.networkManager.log(`Game ended. Winner: ${winner}`, 'info');
            const winnerColor = winner === 'W' ? 'white' : (winner === 'B' ? 'black' : 'Draw');
            this.showGameOver(winnerColor);
             this.gameStatusMessageElement.textContent = `Game Over. Winner: ${winnerColor}.`;
        };

        this.networkManager.onError = (error) => {
            this.networkManager.log(`Network Error: ${error}`, 'error');
             this.gameStatusMessageElement.textContent = `Network Error: ${error}`;
            // Optionally, handle specific errors like -3 (Illegal Move) or -7 (Game Aborted)
             if (error.includes('Illegal Move')) {
                 // Handle illegal move - maybe clear player's last attempted move or re-enable input
                 this.gameStatusMessageElement.textContent = "Invalid move. Please try again.";
                 // Re-evaluate valid moves or revert to previous state if necessary
             } else if (error.includes('Game Aborted')) {
                  // Handle game aborted - clean up game state, show message
                 this.gameStatusMessageElement.textContent = "Game aborted by opponent.";
                 // Disable further game interaction
             } else if (error.includes('Message Misunderstood')) {
                  this.gameStatusMessageElement.textContent = "Opponent misunderstood your message.";
             }
        };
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
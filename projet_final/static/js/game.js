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
        this.networkManager = null;
        this.isServer = false; // Nouvelle propriété pour suivre le statut serveur
        
        // Get references to status elements
        this.playerRoleElement = document.getElementById('player-role');
        this.gameStatusMessageElement = document.getElementById('game-status-message');
        this.initGameButton = document.getElementById('init-game-btn');
        this.currentPlayerElement = document.getElementById('current-player');
        this.soloModesDiv = document.getElementById('solo-modes');
        this.onlineModesDiv = document.getElementById('online-modes');
        this.serverStatusElement = document.getElementById('server-status'); // Nouvel élément pour afficher le statut serveur

        // Initialisation des sons
        this.initializeSounds();
        
        // Initialisation du jeu
        this.initializeBoard();
        this.updateValidMoves(); 
        this.setupEventListeners();
        
        // NetworkManager will be initialized when online mode is selected
        // this.networkManager = new NetworkManager(); // Removed from constructor
        // this.setupNetworkHandlers(); // Removed from constructor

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
            // Initialize NetworkManager and setup handlers ONLY when online mode is selected
            if (!this.networkManager) {
                this.networkManager = new NetworkManager();
                // Attendre que le socket soit initialisé avant de configurer les handlers
                setTimeout(() => {
                    if (this.networkManager && this.networkManager.socket) {
                        this.setupNetworkHandlers();
                        console.log("NetworkManager initialized and handlers setup.");
                    } else {
                        console.error("NetworkManager or socket not properly initialized");
                    }
                }, 100);
            }
            
            // Ajouter les boutons pour choisir le rôle serveur/client
            this.addServerClientButtons();
            
            // Only connect if not already connected
            if (!this.networkManager.isConnected) {
                this.gameStatusMessageElement.textContent = "Select server or client role to start...";
            }
            this.initGameButton.style.display = 'none';
        } else {
            // Disconnect if switching away from online mode
            if (this.networkManager && this.networkManager.isConnected) {
                this.networkManager.disconnect();
                console.log("Disconnecting from server...");
            }
            this.gameStatusMessageElement.textContent = "Solo mode active";
            this.initGameButton.style.display = 'none';
            if (this.playerRoleElement) {
                this.playerRoleElement.textContent = '';
            }
            // Supprimer les boutons serveur/client
            this.removeServerClientButtons();
        }
    }

    addServerClientButtons() {
        // Supprimer d'abord les boutons existants s'ils existent
        this.removeServerClientButtons();

        // Créer les boutons
        const serverBtn = document.createElement('button');
        serverBtn.id = 'server-btn';
        serverBtn.className = 'mode-btn';
        serverBtn.textContent = 'Start as Server (Black)';
        serverBtn.onclick = () => this.startAsServer();
        
        const clientBtn = document.createElement('button');
        clientBtn.id = 'client-btn';
        clientBtn.className = 'mode-btn';
        clientBtn.textContent = 'Start as Client (White)';
        clientBtn.onclick = () => this.startAsClient();
        
        const container = document.createElement('div');
        container.id = 'server-client-buttons';
        container.className = 'mode-buttons';
        container.appendChild(serverBtn);
        container.appendChild(clientBtn);
        
        // Ajouter les boutons dans la div des modes en ligne
        const onlineModesDiv = document.getElementById('online-modes');
        if (onlineModesDiv) {
            // S'assurer que la div est visible
            onlineModesDiv.style.display = 'block';
            onlineModesDiv.appendChild(container);
        } else {
            console.error('Could not find online-modes div');
        }
    }

    removeServerClientButtons() {
        const container = document.getElementById('server-client-buttons');
        if (container) {
            container.remove();
        }
    }

    startAsServer() {
        this.isServer = true;
        this.networkManager.connect(true);
        this.gameStatusMessageElement.textContent = "Starting as server (Black)...";
        if (this.serverStatusElement) {
            this.serverStatusElement.textContent = "Server (Black)";
        }
    }

    startAsClient() {
        this.isServer = false;
        this.networkManager.connect(false);
        this.gameStatusMessageElement.textContent = "Starting as client (White)...";
        if (this.serverStatusElement) {
            this.serverStatusElement.textContent = "Client (White)";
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
                this.networkManager.log(`Sending move ${move} as ${this.networkManager.role}`, 'sent');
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
        // Ensure networkManager is initialized
        if (!this.networkManager) {
            console.error("NetworkManager not initialized. Cannot setup network handlers.");
            return;
        }

        this.networkManager.socket.on('connect', () => {
            console.log('Connected to server');
            this.networkManager.isConnected = true;
            this.networkManager.log('Connected to server', 'success');
            // Game readiness and role assignment is handled by server messages (role_assigned, game_ready)
        });

        this.networkManager.socket.on('disconnect', () => {
            console.log('Disconnected from server');
            this.networkManager.isConnected = false;
             this.networkManager.log('Disconnected from server', 'error');
             this.gameStatusMessageElement.textContent = "Disconnected from server";
             // Clear player role on disconnect
             if (this.playerRoleElement) {
                 this.playerRoleElement.textContent = '';
             }
        });

        // Handle role assignment
        this.networkManager.socket.on('role_assigned', (data) => {
            const role = data.role;
            console.log('Role assigned by server:', role); // Log the assigned role
            this.networkManager.role = role; // Store the assigned role
            if (this.playerRoleElement) {
                this.playerRoleElement.textContent = `Your role: ${role} (${role === 'P1' ? 'Black' : 'White'})`; // Update UI with assigned role and color
            }
            this.gameStatusMessageElement.textContent = `Role assigned: ${role}. Waiting for opponent...`;
             // P1 waits for P2 to initiate the game, P2 can see the init button when game_ready is received
        });
        
        // Handle game ready event
        this.networkManager.socket.on('game_ready', (data) => {
            const message = data.message;
            const role = data.role; // Role is now also sent with game_ready
            console.log('Game Ready:', message);
            this.gameStatusMessageElement.textContent = message;
             // Ensure role is set, though role_assigned should have happened first
             if (!this.networkManager.role && role) {
                 this.networkManager.role = role;
                  if (this.playerRoleElement) {
                     this.playerRoleElement.textContent = `You are ${role}`;
                 }
             }

             // P2 can initiate the game, show the button for P2
             if (this.networkManager.role === 'P2') {
                 this.initGameButton.style.display = 'block';
             } else if (this.networkManager.role === 'P1') {
                 // P1 waits for P2, hide the init button
                 this.initGameButton.style.display = 'none';
             }
        });

        // Handle opponent disconnected
        this.networkManager.socket.on('opponent_disconnected', (data) => {
            const message = data.message;
             const disconnectedRole = data.disconnected_role; // Get the role of the disconnected player
            console.log('Opponent Disconnected:', message);
            this.gameStatusMessageElement.textContent = message;
            this.resetGame(); // Reset the game state
            this.networkManager.isConnected = false; // Update connection status
            this.networkManager.log(`Opponent (${disconnectedRole}) disconnected. Game aborted.`, 'error');
             // Clear player role and hide init button
             if (this.playerRoleElement) {
                 this.playerRoleElement.textContent = '';
             }
             this.initGameButton.style.display = 'none';
        });

        // Handle incoming messages (protocol codes)
        this.networkManager.socket.on('message', (raw_message) => {
            console.log('Received raw message:', raw_message);
            this.networkManager.log(`Received: ${raw_message}`, 'received');
            const { code, args } = this.networkManager.parseMessage(raw_message);

            if (code === -1) {
                // OK - client side logic handles context
                console.log('Received OK from server');
                this.networkManager.log('Server responded OK (-1)', 'success');
            } else if (code === -5) {
                // Message misunderstood
                console.log('Server misunderstood message');
                this.networkManager.log('Server misunderstood message (-5)', 'error');
            } else if (code === -2) {
                 // Internal error
                 console.log('Server internal error');
                 this.networkManager.log('Server internal error (-2)', 'error');
                 this.gameStatusMessageElement.textContent = "Server internal error. Game aborted.";
                 this.resetGame();
                 this.networkManager.isConnected = false;
                 if (this.playerRoleElement) {
                     this.playerRoleElement.textContent = '';
                 }
                 this.initGameButton.style.display = 'none';
            } else if (code === 0) {
                // Game initiated by P2 (received by P1)
                console.log('Game initiated by P2. P1 to make first move.');
                 this.gameStatusMessageElement.textContent = "Game started! Your turn (Black).";
                 this.currentPlayer = 'black'; // P1 is always black
                 document.getElementById('current-player').textContent = 'Black';
                 this.updateValidMoves();
                 this.initGameButton.style.display = 'none'; // Hide init button once game starts
            } else if (code === 1) {
                // Opponent played a move (received by the other player)
                if (args.length === 2) {
                    const move = args[0];
                    const playerProtocol = args[1]; // 'B' or 'W'
                    const playerColor = playerProtocol === 'B' ? 'black' : 'white';
                    console.log(`Opponent (${playerColor}) played move: ${move}`);

                    // Convert move (e.g., C4) to board coordinates (row, col)
                    const col = move.charCodeAt(0) - 65; // 'A' is 65
                    const row = parseInt(move.substring(1)) - 1;
                    
                    if (row >= 0 && row < 8 && col >= 0 && col < 8) {
                         // Simplify: Assume opponent move is valid as validated by server
                         // Just execute the move and update game state
                         // Temporarily set currentPlayer to opponent's color for executeMoveAndAnimate
                         const originalPlayer = this.currentPlayer;
                         this.currentPlayer = playerColor; // Set to opponent's color

                         this.executeMoveAndAnimate(row, col).then(() => {
                             // After executing opponent's move, switch turn back and update
                             this.currentPlayer = originalPlayer; // Restore to original player (who will be the next player)
                             // Toggle current player display
                             document.getElementById('current-player').textContent =
                                 this.currentPlayer === 'black' ? 'Black' : 'White';
                             this.updateValidMoves();
                             this.networkManager.log(`Executed opponent move ${move} (${playerColor})`, 'success');

                             // After executing opponent's move, check for game over
                             if (this.validMoves.size === 0) {
                                  console.log("No valid moves for current player after opponent move. Checking next player.");
                                  // Switch player temporarily to check if the *other* player (the one who just moved) has valid moves
                                  const nextPlayerColor = this.currentPlayer === 'black' ? 'white' : 'black';
                                  const nextPlayerProtocol = nextPlayerColor === 'black' ? 1 : 2; // 1 for black, 2 for white
                                  const validMovesForNextPlayer = this.getValidMovesForBoard(this.board, nextPlayerProtocol);

                                   if (validMovesForNextPlayer.length === 0) {
                                      console.log("Game over: No valid moves for either player after opponent move.");
                                       this.showGameOver(); // Assuming showGameOver handles final score display
                                       this.networkManager.isConnected = false; // Game ended, disconnect
                                        if (this.playerRoleElement) {
                                            this.playerRoleElement.textContent = '';
                                        }
                                        this.initGameButton.style.display = 'none';
                                        this.networkManager.log('Game over due to no valid moves.', 'info');
                                   } else {
                                       // The other player has moves, it's their turn now (which means the current player, after toggle, is the one who CAN move)
                                        console.log("Next player has moves. Their turn.");
                                        // No need to change currentPlayer here, as the logic above already toggled it back
                                   }
                             }

                         }).catch(error => {
                             console.error("Error executing opponent move animation:", error);
                             this.networkManager.log(`Error executing opponent move ${move}: ${error.message}`, 'error');
                             // Handle potential sync issue or error during move execution - perhaps abort game?
                             this.gameStatusMessageElement.textContent = "Error applying opponent move. Game aborted.";
                              this.resetGame();
                              this.networkManager.isConnected = false;
                              if (this.playerRoleElement) {
                                  this.playerRoleElement.textContent = '';
                              }
                              this.initGameButton.style.display = 'none';
                              // Optionally inform the server or the user
                         });

                    } else {
                        console.error('Invalid move format received:', move);
                         this.networkManager.log(`Received invalid move format: ${move}`, 'error');
                         // Handle error - maybe inform server or abort game
                         this.gameStatusMessageElement.textContent = "Received invalid move format from opponent. Game aborted.";
                          this.resetGame();
                          this.networkManager.isConnected = false;
                          if (this.playerRoleElement) {
                              this.playerRoleElement.textContent = '';
                          }
                          this.initGameButton.style.display = 'none';
                    }

                } else {
                    console.warn('Received code 1 with unexpected args:', args);
                    this.networkManager.log('Received code 1 with unexpected args', 'warning');
                }
            } else if (code === 2) {
                // Game end
                if (args.length === 1) {
                    const winner = args[0]; // 'B', 'W', or 'NONE'
                    console.log('Game ended. Winner:', winner);
                    let message = 'Game Over. ';
                    if (winner === 'B') message += 'Black wins!';
                    else if (winner === 'W') message += 'White wins!';
                    else if (winner === 'NONE') message += 'It\'s a draw!';
                     else message += 'Game aborted.'; // Handle -7 case or other aborts

                    this.gameStatusMessageElement.textContent = message;
                    this.showGameOver(winner); // Assuming showGameOver can handle winner info
                    this.networkManager.isConnected = false; // Game ended, disconnect
                     if (this.playerRoleElement) {
                         this.playerRoleElement.textContent = '';
                     }
                     this.initGameButton.style.display = 'none';
                     this.networkManager.log(`Game ended. Winner: ${winner}`, 'info');

                } else {
                    console.warn('Received code 2 with unexpected args:', args);
                    this.networkManager.log('Received code 2 with unexpected args', 'warning');
                }
            } else if (code === 4) {
                // Timeout claimed by opponent
                 console.log('Opponent claimed timeout.');
                 this.networkManager.log('Opponent claimed timeout (4)', 'info');
                 // Client needs to handle the timeout logic and potentially declare winner (Code 2)
                 this.gameStatusMessageElement.textContent = "Opponent claimed timeout.";
            } else if (code === -7) {
                // Game aborted
                 console.log('Game aborted by opponent.');
                 this.networkManager.log('Game aborted by opponent (-7)', 'error');
                 this.gameStatusMessageElement.textContent = "Opponent aborted the game.";
                 this.resetGame();
                 this.networkManager.isConnected = false;
                 if (this.playerRoleElement) {
                     this.playerRoleElement.textContent = '';
                 }
                 this.initGameButton.style.display = 'none';
            }
            // Add handlers for other codes (-3, -6) as needed
        });

        this.networkManager.onServerStatusChanged = (isServer) => {
            this.isServer = isServer;
            if (this.serverStatusElement) {
                this.serverStatusElement.textContent = isServer ? "Server (Black)" : "Client (White)";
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
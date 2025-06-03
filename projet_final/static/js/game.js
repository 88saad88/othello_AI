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
        this.networkManager = new NetworkManager();
        this.setupNetworkHandlers();
        this.isServer = false; // Nouvelle propriété pour suivre le statut serveur
        this.initGameRetryTimer = null;
        this.hasReceivedFirstMove = false;
        this.isNetworkAIThinking = false;
        this.networkAITimeoutTimer = null; // New timeout timer for network AI
        this.maxNetworkAITimeout = 60000; // 60 seconds timeout (cohérent avec le serveur Python)
        this.lastMoveTimestamp = null; // Track last move time
        this.opponentMonitoringTimer = null; // Timer to monitor if opponent can play
        this.gameEnded = false; // Nouvelle propriété pour tracker si la partie est terminée
        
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
        
        console.log('Jeu initialisé avec succès!');
        this.gameStatusMessageElement.textContent = "Select game mode to start...";
    }

    initializeSounds() {
        // Créer des pools de sons pour permettre la lecture simultanée
        this.soundPools = {
            place: Array(3).fill().map(() => new Audio('/static/sounds/place.mp3')),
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
                // Si on est en mode ia-vs-ia, démarrer la partie IA vs IA
                if (this.gameMode === 'ia-vs-ia') {
                    this.currentPlayer = 'black';
                    document.getElementById('current-player').textContent = 'Black';
                    this.updateValidMoves();
                    setTimeout(() => { this.runAIVsAIGame(); }, 500);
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
        this.resetGame();
        this.gameMode = mode;
        if (mode === 'ia-vs-ia') {
            this.currentPlayer = 'black';
            this.updateValidMoves();
            setTimeout(() => { this.runAIVsAIGame(); }, 500);
        }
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
            if (!this.networkManager) {
                this.setupNetworkHandlers();
            }
            this.addServerClientButtons();
            if (!this.networkManager.isConnected) {
                this.gameStatusMessageElement.textContent = "Select server or client role to start...";
            }
            this.initGameButton.style.display = 'none';
        } else {
            if (this.networkManager && this.networkManager.isConnected) {
                this.networkManager.disconnect();
                console.log("Disconnecting from server...");
            }
            this.gameStatusMessageElement.textContent = "Solo mode active";
            this.initGameButton.style.display = 'none';
            if (this.playerRoleElement) {
                this.playerRoleElement.textContent = '';
            }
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
        serverBtn.onclick = () => {
            this.startAsServer();
            this.showOnlineModeButtons();
        };
        
        const clientBtn = document.createElement('button');
        clientBtn.id = 'client-btn';
        clientBtn.className = 'mode-btn';
        clientBtn.textContent = 'Start as Client (White)';
        clientBtn.onclick = () => {
            this.startAsClient();
            this.showOnlineModeButtons();
        };
        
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

    showOnlineModeButtons() {
        // Affiche les boutons de mode de jeu (Online PvP, IA vs IA) après connexion
        const onlineModesDiv = document.getElementById('online-modes');
        // Nettoyer complètement la div online-modes pour éviter tout doublon
        while (onlineModesDiv.firstChild) {
            onlineModesDiv.removeChild(onlineModesDiv.firstChild);
        }
        if (!document.getElementById('online-mode-buttons')) {
            const modeBtnsDiv = document.createElement('div');
            modeBtnsDiv.id = 'online-mode-buttons';
            modeBtnsDiv.className = 'mode-buttons';
            // Bouton PvP
            const pvpBtn = document.createElement('button');
            pvpBtn.id = 'online-pvp-btn';
            pvpBtn.className = 'mode-btn active';
            pvpBtn.textContent = 'Online PvP';
            pvpBtn.onclick = () => {
                this.setOnlineGameMode('pvp');
            };
            // Bouton IA vs IA
            const iaVsIaBtn = document.createElement('button');
            iaVsIaBtn.id = 'ia-vs-ia-btn';
            iaVsIaBtn.className = 'mode-btn';
            iaVsIaBtn.textContent = 'IA vs IA (hard)';
            iaVsIaBtn.onclick = () => {
                this.setOnlineGameMode('ia-vs-ia');
            };
            modeBtnsDiv.appendChild(pvpBtn);
            modeBtnsDiv.appendChild(iaVsIaBtn);
            onlineModesDiv.appendChild(modeBtnsDiv);
        }
    }

    setOnlineGameMode(mode) {
        document.querySelectorAll('#online-mode-buttons .mode-btn').forEach(b => b.classList.remove('active'));
        if (mode === 'pvp') {
            document.getElementById('online-pvp-btn').classList.add('active');
            this.gameMode = 'pvp';
            this.resetGame();
        } else if (mode === 'ia-vs-ia') {
            document.getElementById('ia-vs-ia-btn').classList.add('active');
            this.gameMode = 'ia-vs-ia';
            this.resetGame();
            // Si on est client (P2), envoyer le code 0 automatiquement
            if (this.networkManager && this.networkManager.isConnected && this.networkManager.role === 'P2') {
                this.networkManager.sendInitGame();
                this.startInitGameRetry();
            }
        }
    }

    // Handles clicks on the game board cells
    async handleCellClick(e) {
        // Vérifier si l'IA est en train de réfléchir
        if (this.isAIThinking) {
            console.log("AI is thinking, please wait.");
            return;
        }

        const cell = e.target.closest('.cell');
        if (!cell) return;
        const row = parseInt(cell.dataset.row);
        const col = parseInt(cell.dataset.col);

        // Gestion du mode multijoueur
        if (this.mainMode === 'online') {
            if (!this.networkManager || !this.networkManager.isConnected) {
                console.log("Not connected to server.");
                this.gameStatusMessageElement.textContent = "Not connected to server. Please reconnect.";
                return;
            }
            const localPlayerColor = this.networkManager.role === 'P1' ? 'black' : 'white';
            if (this.currentPlayer !== localPlayerColor) {
                console.log("It's not your turn.");
                this.gameStatusMessageElement.textContent = "It's not your turn.";
                return;
            }
            if (!this.isValidMove(row, col)) {
                console.log("Invalid move");
                this.gameStatusMessageElement.textContent = "Invalid move.";
                return;
            }
            const move = String.fromCharCode(65 + col) + (row + 1).toString();
            const playerProtocol = this.currentPlayer === 'black' ? 'B' : 'W';
            console.log('Avant coup (local):', JSON.parse(JSON.stringify(this.board)), 'currentPlayer:', this.currentPlayer);
            // Appliquer le coup localement tout de suite
            await this.executeMoveAndAnimate(row, col);
            this.renderBoard();
            // Changer de joueur localement
            this.currentPlayer = this.currentPlayer === 'black' ? 'white' : 'black';
            document.getElementById('current-player').textContent =
                this.currentPlayer === 'black' ? 'Black' : 'White';
            this.updateValidMoves();
            // Vérifier la fin de partie
            if (this.checkGameOver()) {
                return;
            }
            // Envoyer le coup au réseau
            this.networkManager.log(`Sending move ${move} as ${this.networkManager.role}`, 'sent');
            this.networkManager.sendMove(move, playerProtocol);
            // Désactiver le plateau si ce n'est plus le tour du joueur local
            const boardElement = document.getElementById('game-board');
            const newLocalPlayerColor = this.networkManager.role === 'P1' ? 'black' : 'white';
            if (this.currentPlayer !== newLocalPlayerColor) {
                if (boardElement) {
                    boardElement.style.pointerEvents = 'none';
                }
                this.gameStatusMessageElement.textContent = "Waiting for opponent's move...";
            } else {
                if (boardElement) {
                    boardElement.style.pointerEvents = 'auto';
                }
                this.gameStatusMessageElement.textContent = "Your turn!";
            }
            return;
        }
        // Si pas en mode online, continuer avec la logique solo/PvP local
        if (!this.isValidMove(row, col)) {
            console.log("Invalid move");
            return;
        }

        // Bloquer le plateau avant d'exécuter le coup
        this.blockBoard();
        
        console.log('Avant coup (local solo):', JSON.parse(JSON.stringify(this.board)), 'currentPlayer:', this.currentPlayer);
        await this.executeMoveAndAnimate(row, col);
        this.renderBoard(); // Force update visuel après coup local solo
        
        // Vérifier la fin de partie avant de changer de joueur
        if (this.checkGameOver()) {
            this.unblockBoard();
            return;
        }

        // Changer de joueur
        this.currentPlayer = this.currentPlayer === 'black' ? 'white' : 'black';
        console.log('Changement de joueur après coup local solo, nouveau currentPlayer:', this.currentPlayer);
        document.getElementById('current-player').textContent =
            this.currentPlayer === 'black' ? 'Black' : 'White';
        this.updateValidMoves();

        // Vérifier si le joueur actuel a des coups valides
        if (this.validMoves.size === 0) {
            const nextPlayer = this.currentPlayer === 'black' ? 'white' : 'black';
            const nextPlayerMoves = this.getValidMovesForBoard(this.board, nextPlayer);
            if (nextPlayerMoves.length === 0) {
                console.log("Game over: No valid moves for either player.");
                this.showGameOver();
                this.unblockBoard();
            } else {
                console.log(`No valid moves for ${this.currentPlayer}, passing turn to ${nextPlayer}`);
                this.currentPlayer = nextPlayer;
                document.getElementById('current-player').textContent =
                    this.currentPlayer === 'black' ? 'Black' : 'White';
                this.updateValidMoves();
            }
        }

        // Gestion du tour de l'IA en mode solo
        if (this.mainMode === 'solo' && this.gameMode.startsWith('ai-')) {
            // Vérifier si c'est le tour de l'IA (blanc) et qu'elle a des coups valides
            if (this.currentPlayer === 'white' && this.validMoves.size > 0) {
                await this.makeAIMove();
            } else {
                this.unblockBoard();
            }
        } else if (this.mainMode === 'solo' && this.gameMode === 'ia-vs-ia') {
            // Ne rien faire ici, la boucle IA vs IA gère tout
            this.unblockBoard();
        } else {
            this.unblockBoard();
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
        console.log('Appel de renderBoard, plateau:', JSON.parse(JSON.stringify(this.board)));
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
        
        // Remove automatic timeout triggering to avoid desynchronization
        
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
        console.log(`[EXECUTE] Avant coup:`, JSON.parse(JSON.stringify(this.board)), 'currentPlayer:', this.currentPlayer, 'move:', {row, col});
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
        // LOG: Plateau après application du coup
        console.log(`[EXECUTE] Après coup:`, JSON.parse(JSON.stringify(this.board)), 'currentPlayer:', this.currentPlayer);
    }

    async makeAIMove() {
        if (this.isAIThinking) return;
        this.isAIThinking = true;
        this.gameStatusMessageElement.textContent = "AI is thinking...";
        
        // Bloquer le plateau pendant que l'IA réfléchit
        this.blockBoard();
        
        // Réduire le délai pour une réponse plus rapide
        await new Promise(resolve => setTimeout(resolve, 400));

        let move;
        switch (this.gameMode) {
            case 'ai-easy':
                move = this.getRandomMove();
                break;
            case 'ai-medium':
                move = this.getMediumAIMove();
                break;
            case 'ai-hard':
                const enhancedAI = new EnhancedAI(this);
                move = enhancedAI.getMove();
                break;
            default:
                move = null;
        }

        this.isAIThinking = false;
        if (move) {
            await this.executeMoveAndAnimate(move.row, move.col);
            this.gameStatusMessageElement.textContent = "Your turn";
            
            // Vérifier la fin de partie après le coup de l'IA
            if (this.checkGameOver()) {
                this.unblockBoard();
                return;
            }

            // Changer de joueur après le coup de l'IA
            this.currentPlayer = 'black';
            document.getElementById('current-player').textContent = 'Black';
            this.updateValidMoves();

            // Vérifier si le joueur humain a des coups valides
            if (this.validMoves.size === 0) {
                const nextPlayerMoves = this.getValidMovesForBoard(this.board, 'white');
                if (nextPlayerMoves.length === 0) {
                    console.log("Game over: No valid moves for either player.");
                    this.showGameOver();
                } else {
                    console.log(`No valid moves for human player, passing turn to AI`);
                    this.currentPlayer = 'white';
                    document.getElementById('current-player').textContent = 'White';
                    this.updateValidMoves();
                    // Lancer un nouveau coup de l'IA si nécessaire
                    if (this.validMoves.size > 0) {
                        await this.makeAIMove();
                    } else {
                        this.unblockBoard();
                    }
                }
            } else {
                this.unblockBoard();
            }
        } else {
            this.gameStatusMessageElement.textContent = "AI has no valid moves";
            // Si l'IA n'a pas de coups valides, vérifier si le joueur humain en a
            this.currentPlayer = 'black';
            document.getElementById('current-player').textContent = 'Black';
            this.updateValidMoves();
            if (this.validMoves.size === 0) {
                console.log("Game over: No valid moves for either player.");
                this.showGameOver();
            }
            this.unblockBoard();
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
            message = `Game Over! Black wins ${blackCount}-${whiteCount}`;
        } else if (whiteCount > blackCount) {
            message = `Game Over! White wins ${whiteCount}-${blackCount}`;
        } else {
            message = `Game Over! It's a tie ${blackCount}-${whiteCount}`;
        }
        
        // Afficher le message de fin de partie
        this.gameStatusMessageElement.textContent = message;
        
        // Désactiver le plateau
        const board = document.getElementById('game-board');
        board.style.pointerEvents = 'none';
        
        // Afficher un bouton pour recommencer
        const restartButton = document.createElement('button');
        restartButton.textContent = 'New Game';
        restartButton.className = 'restart-button';
        restartButton.onclick = () => {
            this.resetGame();
            board.style.pointerEvents = 'auto';
            restartButton.remove();
        };
        
        // Ajouter le bouton après le message de statut
        this.gameStatusMessageElement.parentNode.insertBefore(
            restartButton,
            this.gameStatusMessageElement.nextSibling
        );
        
        // Mettre à jour les scores finaux
        document.getElementById('black-score').textContent = blackCount;
        document.getElementById('white-score').textContent = whiteCount;
        
        // Jouer le son de fin de partie
        if (this.soundEnabled) {
            this.playSound('gameOver');
        }
    }

    checkGameOver() {
        // Vérifier si le plateau est plein
        let isBoardFull = true;
        for (let row = 0; row < 8; row++) {
            for (let col = 0; col < 8; col++) {
                if (this.board[row][col] === null) {
                    isBoardFull = false;
                    break;
                }
            }
            if (!isBoardFull) break;
        }
        
        // Vérifier si les deux joueurs n'ont pas de coups valides
        const blackMoves = this.getValidMovesForBoard(this.board, 'black');
        const whiteMoves = this.getValidMovesForBoard(this.board, 'white');
        const noValidMoves = blackMoves.length === 0 && whiteMoves.length === 0;
        
        // Si le plateau est plein ou aucun joueur n'a de coups valides, la partie est terminée
        if (isBoardFull || noValidMoves) {
            console.log("Game Over detected:", { isBoardFull, noValidMoves });
            this.showGameOver();
            return true;
        }
        
        return false;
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
        // Stop any running AI/game loops
        if (this.aiInterval) clearInterval(this.aiInterval);
        this.isAIThinking = false;
        this.isNetworkAIThinking = false;
        this.clearNetworkAITimeout();
        this.clearOpponentMonitoring();
        this.lastMoveTimestamp = null;
        this.gameEnded = false; // Réinitialiser le flag de fin de partie
        
        // Reset all state
        this.board = Array(8).fill().map(() => Array(8).fill(null));
        this.currentPlayer = 'black';
        this.moveHistory = [];
        this.validMoves = new Set();
        // ... reset UI, scores, etc. ...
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
        if (!this.networkManager) {
            console.error("NetworkManager not initialized. Cannot setup network handlers.");
            return;
        }
        // Bind all network callbacks to this instance
        this.networkManager.onGameInitiatedByOpponent = this.onGameInitiatedByOpponent.bind(this);
        this.networkManager.onOpponentMoveReceived = this.onOpponentMoveReceived.bind(this);
        this.networkManager.onGameEnded = this.onGameEnded.bind(this);
        this.networkManager.onOpponentResigned = this.onOpponentResigned.bind(this);
        this.networkManager.onOpponentClaimedTimeout = this.onOpponentClaimedTimeout.bind(this);
        this.networkManager.onOK = this.onOK.bind(this);
        this.networkManager.onInternalError = this.onInternalError.bind(this);
        this.networkManager.onIllegalMove = this.onIllegalMove.bind(this);
        this.networkManager.onMessageMisunderstood = this.onMessageMisunderstood.bind(this);
        this.networkManager.onMoveLost = this.onMoveLost.bind(this);
        this.networkManager.onGameAborted = this.onGameAborted.bind(this);
        this.networkManager.onServerStatusChanged = (isServer) => {
            this.isServer = isServer;
            if (this.serverStatusElement) {
                this.serverStatusElement.textContent = isServer ? "Server (Black)" : "Client (White)";
            }
        };
    }

    setupSocketListeners() {
        if (!this.networkManager.socket) {
            console.error("Socket not initialized in NetworkManager");
            return;
        }
        this.networkManager.socket.on('connect', () => {
            console.log('Connected to server');
            this.networkManager.isConnected = true;
            this.networkManager.log('Connected to server', 'success');
        });
        this.networkManager.socket.on('disconnect', () => {
            console.log('Disconnected from server');
            this.networkManager.isConnected = false;
            this.networkManager.log('Disconnected from server', 'error');
            this.gameStatusMessageElement.textContent = "Disconnected from server";
            if (this.playerRoleElement) {
                this.playerRoleElement.textContent = '';
            }
            this.initGameButton.style.display = 'none';
            const boardElement = document.getElementById('game-board');
            if (boardElement) {
                boardElement.style.pointerEvents = 'auto';
            }
            this.resetGame();
        });
        this.networkManager.socket.on('role_assigned', (data) => {
            const role = data.role;
            console.log('Role assigned by server:', role);
            this.networkManager.role = role;
            if (this.playerRoleElement) {
                this.playerRoleElement.textContent = `Your role: ${role} (${role === 'P1' ? 'Black' : 'White'})`;
            }
            this.gameStatusMessageElement.textContent = `Role assigned: ${role}. Waiting for opponent...`;
            if (role === 'P1') {
                // P1 commence, plateau activé
                const boardElement = document.getElementById('game-board');
                if (boardElement) {
                    boardElement.style.pointerEvents = 'auto';
                }
                this.gameStatusMessageElement.textContent = "Game started! Your turn (Black).";
                this.initGameButton.style.display = 'none';
            } else {
                // P2 attend, plateau désactivé
                const boardElement = document.getElementById('game-board');
                if (boardElement) {
                    boardElement.style.pointerEvents = 'none';
                }
                this.gameStatusMessageElement.textContent = "Game started! Waiting for opponent's move...";
                this.initGameButton.style.display = 'none';
            }
        });
        this.networkManager.socket.on('game_ready', (data) => {
            const message = data.message;
            const role = data.role;
            this.gameStatusMessageElement.textContent = message;

            if (!this.networkManager.role && role) {
                this.networkManager.role = role;
                if (this.playerRoleElement) {
                    this.playerRoleElement.textContent = `You are ${role}`;
                }
            }

            if (this.networkManager.role === 'P1') {
                // P1 commence, plateau activé
                const boardElement = document.getElementById('game-board');
                if (boardElement) {
                    boardElement.style.pointerEvents = 'auto';
                }
                this.gameStatusMessageElement.textContent = "Game started! Your turn (Black).";
                this.initGameButton.style.display = 'none';
            } else if (this.networkManager.role === 'P2') {
                // P2 attend, plateau désactivé
                const boardElement = document.getElementById('game-board');
                if (boardElement) {
                    boardElement.style.pointerEvents = 'none';
                }
                this.gameStatusMessageElement.textContent = "Game started! Waiting for opponent's move...";
                this.initGameButton.style.display = 'none';
            }
        });
        if (this.initGameButton) {
            this.initGameButton.onclick = () => {
                console.log("Init Game button clicked by P2");
                if (this.networkManager && this.networkManager.isConnected && this.networkManager.role === 'P2') {
                    console.log("Sending code 0 to initiate game...");
                    this.networkManager.sendInitGame();
                    this.initGameButton.style.display = 'none';
                    this.gameStatusMessageElement.textContent = "Game initiated. Waiting for P1's first move...";
                    const boardElement = document.getElementById('game-board');
                    if (boardElement) {
                        boardElement.style.pointerEvents = 'none';
                    }
                    this.startInitGameRetry();
                } else {
                    console.warn("Init Game button clicked but not P2 or not connected.");
                    this.gameStatusMessageElement.textContent = "Cannot initiate game. Not P2 or not connected.";
                }
            };
        }
    }

    // --- Network Callbacks as class methods ---
    onGameInitiatedByOpponent() {
        console.log('[Network Callback] onGameInitiatedByOpponent');
        // Arrêter le retry d'init dès qu'on reçoit ce message
        this.hasReceivedFirstMove = true;
        this.stopInitGameRetry();
        
        // Reinitialize the board to ensure clean state
        this.initializeBoard();
        this.currentPlayer = 'black'; // Black (P1) always starts first
        document.getElementById('current-player').textContent = 'Black';
        this.updateValidMoves();
        this.initGameButton.style.display = 'none';
        
        if (this.networkManager.role === 'P1') {
            // P1 (Black) starts the game
            this.gameStatusMessageElement.textContent = "Game started! Your turn (Black).";
            const boardElement = document.getElementById('game-board');
            if (boardElement) {
                boardElement.style.pointerEvents = 'auto';
            }
            // IA vs IA online : launch AI only if we are P1 and it's black's turn
            if (this.gameMode === 'ia-vs-ia') {
                console.log('[onGameInitiatedByOpponent] P1 in IA vs IA mode, starting AI move...');
                if (this.validMoves.size > 0) {
                    setTimeout(() => this.makeNetworkAIMoveWithTimeout(), 600);
                } else {
                    console.log('[onGameInitiatedByOpponent] P1 has no valid moves at start. Triggering timeout check...');
                    setTimeout(() => this.makeNetworkAIMoveWithTimeout(), 100);
                }
            }
        } else {
            // P2 (White) waits for P1's first move
            this.gameStatusMessageElement.textContent = "Game started! Waiting for opponent's move...";
            const boardElement = document.getElementById('game-board');
            if (boardElement) {
                boardElement.style.pointerEvents = 'none';
            }
        }
    }

    async onOpponentMoveReceived(move, playerProtocol, boardJson) {
        console.log('[Network Callback] onOpponentMoveReceived', new Date().toLocaleTimeString(), move, playerProtocol, boardJson);
        this.lastMoveTimestamp = Date.now();
        
        // Clear any pending AI timeout since we received a response
        this.clearNetworkAITimeout();
        this.isNetworkAIThinking = false;
        
        // Arrêter le retry d'init dès qu'on reçoit ce message
        this.hasReceivedFirstMove = true;
        this.stopInitGameRetry();

        if (boardJson) {
            // LOG: Plateau local avant synchro
            console.log('[SYNC] Plateau local AVANT synchro:', new Date().toLocaleTimeString(), JSON.parse(JSON.stringify(this.board)), 'currentPlayer:', this.currentPlayer);
            this.board = JSON.parse(boardJson);
            
            // Handle NONE move (opponent passed)
            if (move === 'NONE') {
                console.log('[SYNC] Opponent sent NONE - they passed their turn');
                // The server has already switched the turn, so currentPlayer should be us
                const localPlayerColor = this.networkManager.role === 'P1' ? 'black' : 'white';
                this.currentPlayer = localPlayerColor;
                
                console.log('[SYNC] Turn passed to us after opponent NONE move');
                document.getElementById('current-player').textContent = localPlayerColor === 'black' ? 'Black' : 'White';
                this.updateValidMoves();
                this.updateScores();
                
                // Update UI - it's our turn now
                const boardElement = document.getElementById('game-board');
                if (boardElement) boardElement.style.pointerEvents = 'auto';
                this.gameStatusMessageElement.textContent = "Opponent passed. Your turn!";
                
                // Check for game over first
                if (this.checkGameOver()) {
                    console.log('[onOpponentMoveReceived] Game Over detected after processing move.');
                    return;
                }

                // IA vs IA online: trigger AI move if it's our turn
                if (this.gameMode === 'ia-vs-ia') {
                    console.log('[SYNC][PRE-IA] Triggering AI move:', new Date().toLocaleTimeString(), 'currentPlayer:', this.currentPlayer, 'localPlayerColor:', localPlayerColor, 'validMoves.size:', this.validMoves.size);
                    if (this.validMoves.size > 0) {
                        // Use a delay to ensure UI updates are processed
                        setTimeout(() => this.makeNetworkAIMoveWithTimeout(), 200);
                    } else {
                        // No valid moves for us - immediately trigger timeout to check turn passing
                        console.log('[SYNC][PRE-IA] No valid moves for us. Triggering immediate timeout check...');
                        setTimeout(() => this.makeNetworkAIMoveWithTimeout(), 100);
                    }
                }
            }
            
            // Determine the current player based on server state for normal moves
            // The playerProtocol indicates who just played, so next player is the opposite
            const lastPlayerColor = playerProtocol === 'B' ? 'black' : 'white';
            this.currentPlayer = lastPlayerColor === 'black' ? 'white' : 'black';

            // LOG: Plateau local APRES synchro
            console.log('[SYNC] Plateau local APRES synchro:', new Date().toLocaleTimeString(), JSON.parse(JSON.stringify(this.board)), 'currentPlayer:', this.currentPlayer);
            console.log('[SYNC] currentPlayer mis à jour après réception:', new Date().toLocaleTimeString(), this.currentPlayer, 'role local:', this.networkManager.role);

            // Update UI and valid moves based on the new state
            this.renderBoard();
            this.updateValidMoves();

            // Determine local player color and update UI accordingly
            const localPlayerColor = this.networkManager.role === 'P1' ? 'black' : 'white';
            const isMyTurn = this.currentPlayer === localPlayerColor;
            
            // Update UI based on turn
            const boardElement = document.getElementById('game-board');
            if (isMyTurn && this.validMoves.size > 0) {
                if (boardElement) boardElement.style.pointerEvents = 'auto';
                this.gameStatusMessageElement.textContent = "Your turn!";
            } else {
                if (boardElement) boardElement.style.pointerEvents = 'none';
                if (this.validMoves.size === 0) {
                    this.gameStatusMessageElement.textContent = `No valid moves. Waiting...`;
                } else {
                    this.gameStatusMessageElement.textContent = "Waiting for opponent's move...";
                }
            }

            // Check for game over first
            if (this.checkGameOver()) {
                console.log('[onOpponentMoveReceived] Game Over detected after processing move.');
                this.renderBoard();
                return;
            }

            // IA vs IA online: trigger AI move if it's our turn
            if (this.gameMode === 'ia-vs-ia' && isMyTurn) {
                console.log('[SYNC][PRE-IA] Triggering AI move:', new Date().toLocaleTimeString(), 'currentPlayer:', this.currentPlayer, 'localPlayerColor:', localPlayerColor, 'validMoves.size:', this.validMoves.size);
                if (this.validMoves.size > 0) {
                    // Use a delay to ensure UI updates are processed
                    setTimeout(() => this.makeNetworkAIMoveWithTimeout(), 200);
                } else {
                    // No valid moves for us - immediately trigger timeout to check turn passing
                    console.log('[SYNC][PRE-IA] No valid moves for us. Triggering immediate timeout check...');
                    setTimeout(() => this.makeNetworkAIMoveWithTimeout(), 100);
                }
            }
        } else {
            console.warn('Received move without boardJson. This fallback logic might be a source of desync.');
            this.networkManager.log(`Received move without boardJson: ${move}. State may be inconsistent.`, 'warning');
            this.gameStatusMessageElement.textContent = "Received move with incomplete data. Game state may be inconsistent.";
        }
    }

    onGameEnded(winner) {
        console.log('[Network Callback] onGameEnded - Final game state processing', winner);
        
        // Marquer la partie comme terminée
        this.gameEnded = true;
        
        // Nettoyer tous les timers et états liés à l'IA
        this.clearNetworkAITimeout();
        this.clearOpponentMonitoring();
        this.isNetworkAIThinking = false;
        
        // Force a final board and score update to ensure we have the latest state
        this.renderBoard();
        this.updateScores();
        console.log('[onGameEnded] Final scores - Black:', this.countPieces('black'), 'White:', this.countPieces('white'));
        
        // Show the game over message after ensuring UI is updated
        setTimeout(() => {
            let message = 'Game Over. ';
            if (winner === 'B') message += 'Black wins!';
            else if (winner === 'W') message += 'White wins!';
            else if (winner === 'NONE') message += 'It\'s a draw!';
            else if (winner === 'ABORTED') message += 'Game aborted.';
            else message += `Unknown outcome: ${winner}`;
            this.gameStatusMessageElement.textContent = message;
            this.showGameOver();
        }, 100); // Reduced delay since board should already be updated
        
        this.networkManager.isConnected = false;
        if (this.playerRoleElement) { this.playerRoleElement.textContent = ''; }
        this.initGameButton.style.display = 'none';
        const boardElement = document.getElementById('game-board');
        if (boardElement) { boardElement.style.pointerEvents = 'auto'; }
    }

    onOpponentResigned() {
        console.log('[Network Callback] onOpponentResigned');
        this.networkManager.log('Opponent resigned (3)', 'info');
        this.gameStatusMessageElement.textContent = "Opponent resigned. Game ending...";
    }

    onOpponentClaimedTimeout() {
        console.log('[Network Callback] onOpponentClaimedTimeout');
        this.networkManager.log('Opponent claimed timeout (4)', 'info');
        this.gameStatusMessageElement.textContent = "Opponent claimed timeout. Waiting for server/opponent response...";
    }

    onOK() {
        console.log('[Network Callback] onOK');
        this.networkManager.log('Server responded OK (-1)', 'success');
        const boardElement = document.getElementById('game-board');
        if (boardElement) {
            boardElement.style.pointerEvents = 'none';
        }
        this.gameStatusMessageElement.textContent = "Waiting for opponent's move...";
    }

    onInternalError() {
        console.log('[Network Callback] onInternalError');
        this.networkManager.log('Server internal error (-2)', 'error');
        this.gameStatusMessageElement.textContent = "Server internal error. Game aborted.";
        this.resetGame();
        this.networkManager.isConnected = false;
        if (this.playerRoleElement) { this.playerRoleElement.textContent = ''; }
        this.initGameButton.style.display = 'none';
        const boardElement = document.getElementById('game-board');
        if (boardElement) { boardElement.style.pointerEvents = 'auto'; }
    }

    onIllegalMove() {
        console.log('[Network Callback] onIllegalMove');
        this.clearNetworkAITimeout();
        this.isNetworkAIThinking = false;
        this.networkManager.log('Server reported Illegal Move (-3)', 'warning');
        this.gameStatusMessageElement.textContent = "Your last move was illegal. Please try again.";
        const boardElement = document.getElementById('game-board');
        if (boardElement) {
            boardElement.style.pointerEvents = 'auto';
        }
        this.updateValidMoves();
        
        // If in IA vs IA mode and it's still our turn, retry with a different move
        if (this.gameMode === 'ia-vs-ia') {
            const localPlayerColor = this.networkManager.role === 'P1' ? 'black' : 'white';
            if (this.currentPlayer === localPlayerColor && this.validMoves.size > 0) {
                console.log('[onIllegalMove] Retrying AI move after illegal move in 1 second...');
                setTimeout(() => this.makeNetworkAIMoveWithTimeout(), 1000);
            }
        }
    }

    onMessageMisunderstood() {
        console.log('[Network Callback] onMessageMisunderstood');
        this.networkManager.log('Server misunderstood message (-5)', 'error');
        this.gameStatusMessageElement.textContent = "Server misunderstood your last message.";
    }

    onMoveLost(move, player) {
        console.log('[Network Callback] onMoveLost', move, player);
        this.networkManager.log(`Server reported Move Lost (-6) for ${move} by ${player}`, 'warning');
        this.gameStatusMessageElement.textContent = `Your move ${move} was lost. Please try sending it again.`;
        const boardElement = document.getElementById('game-board');
        if (boardElement) {
            boardElement.style.pointerEvents = 'auto';
        }
    }

    onGameAborted() {
        console.log('[Network Callback] onGameAborted');
        
        // Marquer la partie comme terminée
        this.gameEnded = true;
        
        // Nettoyer tous les timers et états liés à l'IA
        this.clearNetworkAITimeout();
        this.clearOpponentMonitoring();
        this.isNetworkAIThinking = false;
        
        this.networkManager.log('Game aborted (-7)', 'warning');
        this.gameStatusMessageElement.textContent = "Game aborted by opponent.";
        this.resetGame();
        this.networkManager.isConnected = false;
        if (this.playerRoleElement) { this.playerRoleElement.textContent = ''; }
        this.initGameButton.style.display = 'none';
        const boardElement = document.getElementById('game-board');
        if (boardElement) { boardElement.style.pointerEvents = 'auto'; }
    }

    async runAIVsAIGame() {
        // Boucle IA vs IA : chaque couleur joue à tour de rôle avec l'IA hard
        if (this.checkGameOver()) return;
        if (this.gameMode !== 'ia-vs-ia') return;
        if (this.validMoves.size === 0) {
            // Passer le tour si aucun coup valide
            this.currentPlayer = this.currentPlayer === 'black' ? 'white' : 'black';
            this.updateValidMoves();
            if (this.validMoves.size === 0) {
                this.showGameOver();
                return;
            }
        }
        // IA hard joue pour la couleur courante
        const enhancedAI = new EnhancedAI(this);
        const move = enhancedAI.getMove();
        if (move) {
            await this.executeMoveAndAnimate(move.row, move.col);
            this.renderBoard();
            this.currentPlayer = this.currentPlayer === 'black' ? 'white' : 'black';
            document.getElementById('current-player').textContent = this.currentPlayer === 'black' ? 'Black' : 'White';
            this.updateValidMoves();
            setTimeout(() => { this.runAIVsAIGame(); }, 400);
        } else {
            // Aucun coup possible, passer le tour
            this.currentPlayer = this.currentPlayer === 'black' ? 'white' : 'black';
            this.updateValidMoves();
            setTimeout(() => { this.runAIVsAIGame(); }, 400);
        }
    }

    startInitGameRetry() {
        this.hasReceivedFirstMove = false;
        if (this.initGameRetryTimer) clearInterval(this.initGameRetryTimer);
        this.initGameRetryTimer = setInterval(() => {
            if (!this.hasReceivedFirstMove && this.networkManager && this.networkManager.isConnected && this.networkManager.role === 'P2') {
                console.log("[Retry] Resending code 0 to initiate game...");
                this.networkManager.sendInitGame();
            }
        }, 20000); // 20 secondes
    }

    stopInitGameRetry() {
        if (this.initGameRetryTimer) {
            clearInterval(this.initGameRetryTimer);
            this.initGameRetryTimer = null;
        }
    }

    startAsServer() {
        this.isServer = true;
        this.networkManager.connect(true).then(() => {
            this.setupSocketListeners();
            this.gameStatusMessageElement.textContent = "Starting as server (Black)...";
            if (this.serverStatusElement) {
                this.serverStatusElement.textContent = "Server (Black)";
            }
        }).catch(error => {
            console.error("Failed to start as server:", error);
            this.gameStatusMessageElement.textContent = "Failed to start as server. Please try again.";
        });
    }

    startAsClient() {
        this.isServer = false;
        this.networkManager.connect(false).then(() => {
            this.setupSocketListeners();
            this.gameStatusMessageElement.textContent = "Starting as client (White)...";
            if (this.serverStatusElement) {
                this.serverStatusElement.textContent = "Client (White)";
            }
        }).catch(error => {
            console.error("Failed to start as client:", error);
            this.gameStatusMessageElement.textContent = "Failed to start as client. Please try again.";
        });
    }

    async makeNetworkAIMoveWithTimeout() {
        // Ne pas jouer si la partie est terminée
        if (this.gameEnded) {
            console.log('[makeNetworkAIMoveWithTimeout] Game has ended, aborting AI move');
            return;
        }
        
        // Clear any existing timeout first
        this.clearNetworkAITimeout();
        
        // Determine timeout duration based on whether current player has valid moves
        const localPlayerColor = this.networkManager.role === 'P1' ? 'black' : 'white';
        const hasValidMoves = this.currentPlayer === localPlayerColor && this.validMoves.size > 0;
        const timeoutDuration = hasValidMoves ? this.maxNetworkAITimeout : 1000; // 1 second if no moves, 15 seconds if moves available
        
        console.log('[makeNetworkAIMoveWithTimeout] Setting timeout:', timeoutDuration, 'ms, hasValidMoves:', hasValidMoves, 'validMoves.size:', this.validMoves.size);
        
        // Set up timeout to prevent getting stuck
        this.networkAITimeoutTimer = setTimeout(() => {
            // Ne pas relancer si la partie est terminée
            if (this.gameEnded) {
                console.log('[TIMEOUT] Game has ended, not retrying AI move');
                this.isNetworkAIThinking = false;
                this.networkAITimeoutTimer = null;
                return;
            }
            
            console.warn('[TIMEOUT] Network AI move timed out. Resetting state.');
            this.isNetworkAIThinking = false;
            this.networkAITimeoutTimer = null;
            
            const localPlayerColor = this.networkManager.role === 'P1' ? 'black' : 'white';
            
            // Simple retry logic - if we should be playing and have moves, try again
            if (this.gameMode === 'ia-vs-ia' && this.currentPlayer === localPlayerColor && this.validMoves.size > 0) {
                console.log('[TIMEOUT] Retrying AI move after timeout...');
                setTimeout(() => this.makeNetworkAIMoveWithTimeout(), 500);
            }
        }, timeoutDuration);
        
        // Now attempt the AI move
        await this.makeNetworkAIMove();
    }

    async makeNetworkAIMove() {
        // Ne pas jouer si la partie est terminée
        if (this.gameEnded) {
            console.log('[makeNetworkAIMove] Game has ended, aborting AI move');
            return;
        }
        
        if (this.gameMode !== 'ia-vs-ia' || !this.networkManager.isConnected) {
            console.log('[makeNetworkAIMove] Not in IA vs IA mode or not connected.');
            return;
        }
        
        if (this.isNetworkAIThinking) {
            console.log('[makeNetworkAIMove] AI is already thinking. Aborting.', new Date().toLocaleTimeString());
            return;
        }
        
        const localPlayerColor = this.networkManager.role === 'P1' ? 'black' : 'white';
        if (this.currentPlayer !== localPlayerColor) {
            console.log('[makeNetworkAIMove] Not my turn.', new Date().toLocaleTimeString(), 'currentPlayer:', this.currentPlayer, 'localPlayerColor:', localPlayerColor);
            return;
        }
        
        // Check if AI has any valid moves
        if (this.validMoves.size === 0) {
            console.log('[makeNetworkAIMove] No valid moves for', this.currentPlayer, '. Sending NONE move.');
            this.isNetworkAIThinking = false;
            this.clearNetworkAITimeout();
            
            // Send NONE move according to protocol
            const playerProtocol = this.currentPlayer === 'black' ? 'B' : 'W';
            console.log('[makeNetworkAIMove] AI (for', this.currentPlayer, ') sending NONE move', new Date().toLocaleTimeString());
            this.networkManager.sendMove('NONE', playerProtocol);
            return;
        }

        this.isNetworkAIThinking = true;
        console.log('[makeNetworkAIMove] AI (for', this.currentPlayer, ') is calculating move...', new Date().toLocaleTimeString());

        try {
            // Add a small delay for AI "thinking" time
            await new Promise(resolve => setTimeout(resolve, 300));
            
            const enhancedAI = new EnhancedAI(this);
            const move = enhancedAI.getMove();

            if (move && this.isNetworkAIThinking) { // Double-check we're still supposed to be thinking
                const moveStr = String.fromCharCode(65 + move.col) + (move.row + 1).toString();
                const playerProtocol = this.currentPlayer === 'black' ? 'B' : 'W';
                console.log('[makeNetworkAIMove] AI (for', this.currentPlayer, ') sending move:', moveStr, new Date().toLocaleTimeString());
                this.networkManager.sendMove(moveStr, playerProtocol);
                // isNetworkAIThinking will be reset when server responds or timeout occurs
            } else if (!move) {
                console.warn('[makeNetworkAIMove] AI (for', this.currentPlayer, ') returned no move, but validMoves > 0. No message sent.', new Date().toLocaleTimeString());
                this.isNetworkAIThinking = false;
                this.clearNetworkAITimeout();
            } else {
                console.log('[makeNetworkAIMove] AI thinking was cancelled before sending move.');
                this.isNetworkAIThinking = false;
                this.clearNetworkAITimeout();
            }
        } catch (error) {
            console.error('[makeNetworkAIMove] Error during AI move calculation:', error);
            this.isNetworkAIThinking = false;
            this.clearNetworkAITimeout();
        }
    }

    clearNetworkAITimeout() {
        if (this.networkAITimeoutTimer) {
            clearTimeout(this.networkAITimeoutTimer);
            this.networkAITimeoutTimer = null;
        }
    }

    startOpponentMonitoring() {
        // Clear any existing monitoring
        if (this.opponentMonitoringTimer) {
            clearTimeout(this.opponentMonitoringTimer);
        }

        // Monitor if opponent can play every 3 seconds
        this.opponentMonitoringTimer = setTimeout(() => {
            const localPlayerColor = this.networkManager.role === 'P1' ? 'black' : 'white';
            const opponentColor = localPlayerColor === 'black' ? 'white' : 'black';
            
            // Check if it's still opponent's turn and they have no valid moves
            if (this.currentPlayer === opponentColor) {
                const opponentMoves = this.getValidMovesForBoard(this.board, opponentColor);
                
                if (opponentMoves.length === 0) {
                    console.log('[MONITORING] Opponent has no valid moves. Taking back the turn...');
                    
                    // Take back the turn
                    this.currentPlayer = localPlayerColor;
                    document.getElementById('current-player').textContent = localPlayerColor === 'black' ? 'Black' : 'White';
                    this.updateValidMoves();
                    this.updateScores();
                    
                    // Check if we can play
                    if (this.validMoves.size > 0) {
                        console.log('[MONITORING] We can play after taking back turn. Triggering AI...');
                        this.gameStatusMessageElement.textContent = "Opponent passed. Your turn!";
                        setTimeout(() => this.makeNetworkAIMoveWithTimeout(), 200);
                    } else {
                        console.log('[MONITORING] Neither player can play. Game over.');
                        this.showGameOver();
                    }
                } else {
                    console.log('[MONITORING] Opponent still has moves. Continuing to wait...');
                    // Continue monitoring
                    this.startOpponentMonitoring();
                }
            }
        }, 3000); // Check every 3 seconds
    }

    clearOpponentMonitoring() {
        if (this.opponentMonitoringTimer) {
            clearTimeout(this.opponentMonitoringTimer);
            this.opponentMonitoringTimer = null;
        }
    }

    // Nouvelle méthode pour bloquer le plateau
    blockBoard() {
        const boardElement = document.getElementById('game-board');
        if (boardElement) {
            boardElement.style.pointerEvents = 'none';
            boardElement.style.opacity = '0.7';
        }
        // Désactiver également les boutons de contrôle
        const controlButtons = document.querySelectorAll('.control-btn');
        controlButtons.forEach(btn => {
            btn.disabled = true;
            btn.style.opacity = '0.5';
        });
    }

    // Nouvelle méthode pour débloquer le plateau
    unblockBoard() {
        const boardElement = document.getElementById('game-board');
        if (boardElement) {
            boardElement.style.pointerEvents = 'auto';
            boardElement.style.opacity = '1';
        }
        // Réactiver les boutons de contrôle
        const controlButtons = document.querySelectorAll('.control-btn');
        controlButtons.forEach(btn => {
            btn.disabled = false;
            btn.style.opacity = '1';
        });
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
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
        this.serverStatusElement = document.getElementById('server-status'); // Nouvel élément pour afficher le statut serveur

        // Initialisation des sons
        this.initializeSounds();
        
        // Initialisation du jeu
        this.initializeBoard();
        this.updateValidMoves(); 
        this.setupEventListeners();
        
        console.log('Jeu initialisé avec succès!');
        if (this.gameStatusMessageElement) {
            this.gameStatusMessageElement.textContent = "Game ready - Click to play!";
        }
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
        // Solo mode buttons (hidden buttons for compatibility)
        const pvpBtn = document.getElementById('pvp-btn');
        const aiEasyBtn = document.getElementById('ai-easy-btn');
        const aiMediumBtn = document.getElementById('ai-medium-btn');
        const aiHardBtn = document.getElementById('ai-hard-btn');

        if (pvpBtn) {
            pvpBtn.addEventListener('click', () => {
                this.gameMode = 'pvp';
                console.log("Game mode changed to:", this.gameMode);
                this.resetGame();
            });
        }

        if (aiEasyBtn) {
            aiEasyBtn.addEventListener('click', () => {
                this.gameMode = 'ai-easy';
                this.mainMode = 'solo'; // S'assurer que mainMode est défini
                console.log("Game mode changed to:", this.gameMode, "mainMode:", this.mainMode);
                this.resetGame();
                // S'assurer que c'est le tour du joueur humain
                this.currentPlayer = 'black';
                document.getElementById('current-player').textContent = 'Black';
                this.updateValidMoves();
            });
        }

        if (aiMediumBtn) {
            aiMediumBtn.addEventListener('click', () => {
                this.gameMode = 'ai-medium';
                this.mainMode = 'solo'; // S'assurer que mainMode est défini
                console.log("Game mode changed to:", this.gameMode, "mainMode:", this.mainMode);
                this.resetGame();
                // S'assurer que c'est le tour du joueur humain
                this.currentPlayer = 'black';
                document.getElementById('current-player').textContent = 'Black';
                this.updateValidMoves();
            });
        }

        if (aiHardBtn) {
            aiHardBtn.addEventListener('click', () => {
                this.gameMode = 'ai-hard';
                this.mainMode = 'solo'; // S'assurer que mainMode est défini
                console.log("Game mode changed to:", this.gameMode, "mainMode:", this.mainMode);
                this.resetGame();
                // S'assurer que c'est le tour du joueur humain
                this.currentPlayer = 'black';
                document.getElementById('current-player').textContent = 'Black';
                this.updateValidMoves();
            });
        }

        // Boutons de contrôle
        const restartBtn = document.getElementById('restart-btn');
        const undoBtn = document.getElementById('undo-btn');
        const hintBtn = document.getElementById('hint-btn');
        const resignBtn = document.getElementById('resign-btn');

        if (restartBtn) {
            restartBtn.addEventListener('click', () => this.resetGame());
        }
        if (undoBtn) {
            undoBtn.addEventListener('click', () => this.undoLastMove());
        }
        if (hintBtn) {
            hintBtn.addEventListener('click', () => this.showHint());
        }
        if (resignBtn) {
            resignBtn.addEventListener('click', () => this.handleResign());
        }

        // Plateau de jeu
        const boardElement = document.getElementById('game-board');
        if (boardElement) {
            boardElement.addEventListener('click', (e) => this.handleCellClick(e));
        }

        // Boutons de thème et audio
        const themeBtn = document.getElementById('theme-btn');
        if (themeBtn) {
            themeBtn.addEventListener('click', () => toggleTheme());
        }

        const soundBtn = document.getElementById('sound-btn');
        if (soundBtn) {
            soundBtn.addEventListener('click', () => this.toggleSound());
        }

        const muteBtn = document.getElementById('mute-btn');
        if (muteBtn) {
            muteBtn.addEventListener('click', () => this.toggleSound());
        }
    }

    setMainMode(mode) {
        this.resetGame();
        
        if (mode === 'online') {
            // En mode online, activer automatiquement IA vs IA
            this.gameMode = 'ia-vs-ia';
            console.log('Online mode activated - Auto-setting to IA vs IA');
        } else if (mode === 'ia-vs-ia') {
            this.gameMode = 'ia-vs-ia';
            this.currentPlayer = 'black';
            this.updateValidMoves();
            setTimeout(() => { this.runAIVsAIGame(); }, 500);
        } else {
            this.gameMode = mode;
        }
        
        this.mainMode = mode;
        
        // Reset game state
        this.resetGame();
        
        // Update status message based on mode
        if (this.gameStatusMessageElement) {
            if (mode === 'online') {
                this.gameStatusMessageElement.textContent = "Online mode - Ready to connect (IA vs IA)";
            } else {
                this.gameStatusMessageElement.textContent = "Solo mode active";
            }
        }
        
        // Hide init game button by default
        if (this.initGameButton) {
            this.initGameButton.style.display = 'none';
        }
        
        // Clear player role if switching to solo
        if (mode !== 'online' && this.playerRoleElement) {
            this.playerRoleElement.textContent = '';
        }
    }

    addServerClientButtons() {
        // Cette méthode n'est plus nécessaire avec la nouvelle architecture
        console.log('addServerClientButtons - method deprecated');
    }

    removeServerClientButtons() {
        // Cette méthode n'est plus nécessaire avec la nouvelle architecture
        console.log('removeServerClientButtons - method deprecated');
    }

    showOnlineModeButtons() {
        // Cette méthode n'est plus nécessaire avec la nouvelle architecture
        console.log('showOnlineModeButtons - method deprecated');
    }

    setOnlineGameMode(mode) {
        // Cette méthode n'est plus nécessaire avec la nouvelle architecture
        console.log('setOnlineGameMode - method deprecated');
        this.gameMode = mode;
        this.resetGame();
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
        console.log('makeAIMove: gameMode =', this.gameMode);
        
        switch (this.gameMode) {
            case 'ai-easy':
                console.log('Utilisation de l\'IA easy');
                move = this.getRandomMove();
                break;
            case 'ai-medium':
                console.log('Utilisation de l\'IA medium');
                move = this.getMediumAIMove();
                break;
            case 'ai-hard':
                console.log('Utilisation de l\'IA hard');
                try {
                    const enhancedAI = new EnhancedAI(this);
                    console.log('EnhancedAI créée, calcul du coup...');
                    move = enhancedAI.getMove();
                    console.log('Coup calculé par l\'IA hard:', move);
                } catch (error) {
                    console.error('Erreur lors du calcul de l\'IA hard:', error);
                    // Fallback vers l'IA medium
                    console.log('Fallback vers l\'IA medium');
                    move = this.getMediumAIMove();
                }
                break;
            default:
                console.log('Mode IA non reconnu:', this.gameMode);
                move = null;
        }

        console.log('Coup final choisi:', move);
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
            return { row, col };
        });

        if (moves.length === 0) return null;

        let bestMove = null;
        let bestScore = -Infinity;

        // Medium AI : minimax avec profondeur 4
        for (const move of moves) {
            const score = this.evaluateMoveWithMinimax(move.row, move.col, 4);
            if (score > bestScore) {
                bestScore = score;
                bestMove = move;
            }
        }

        return bestMove;
    }

    evaluateMoveWithMinimax(row, col, maxDepth) {
        // Créer une copie du plateau
        const boardCopy = this.board.map(row => [...row]);
        
        // Appliquer le coup
        const piecesToFlip = this.getPiecesToFlipForBoard(boardCopy, row, col, this.currentPlayer);
        boardCopy[row][col] = this.currentPlayer;
        for (const [r, c] of piecesToFlip) {
            boardCopy[r][c] = this.currentPlayer;
        }

        // Utiliser minimax pour évaluer
        return this.minimax(boardCopy, maxDepth - 1, false, -Infinity, Infinity, this.currentPlayer);
    }

    minimax(board, depth, isMaximizing, alpha, beta, originalPlayer) {
        if (depth === 0) {
            return this.evaluatePositionAdvanced(board, originalPlayer);
        }

        const currentPlayer = isMaximizing ? originalPlayer : (originalPlayer === 'black' ? 'white' : 'black');
        const validMoves = this.getValidMovesForBoard(board, currentPlayer);

        if (validMoves.length === 0) {
            // Pas de coups valides, passer le tour
            const opponent = currentPlayer === 'black' ? 'white' : 'black';
            const opponentMoves = this.getValidMovesForBoard(board, opponent);
            
            if (opponentMoves.length === 0) {
                // Fin de partie
                return this.evaluatePositionAdvanced(board, originalPlayer);
            }
            
            // Passer le tour
            return this.minimax(board, depth - 1, !isMaximizing, alpha, beta, originalPlayer);
        }

        if (isMaximizing) {
            let maxScore = -Infinity;
            for (const move of validMoves) {
                const newBoard = board.map(row => [...row]);
                const piecesToFlip = this.getPiecesToFlipForBoard(newBoard, move.row, move.col, currentPlayer);
                newBoard[move.row][move.col] = currentPlayer;
                for (const [r, c] of piecesToFlip) {
                    newBoard[r][c] = currentPlayer;
                }
                
                const score = this.minimax(newBoard, depth - 1, false, alpha, beta, originalPlayer);
                maxScore = Math.max(maxScore, score);
                alpha = Math.max(alpha, score);
                
                if (beta <= alpha) break; // Élagage alpha-beta
            }
            return maxScore;
        } else {
            let minScore = Infinity;
            for (const move of validMoves) {
                const newBoard = board.map(row => [...row]);
                const piecesToFlip = this.getPiecesToFlipForBoard(newBoard, move.row, move.col, currentPlayer);
                newBoard[move.row][move.col] = currentPlayer;
                for (const [r, c] of piecesToFlip) {
                    newBoard[r][c] = currentPlayer;
                }
                
                const score = this.minimax(newBoard, depth - 1, true, alpha, beta, originalPlayer);
                minScore = Math.min(minScore, score);
                beta = Math.min(beta, score);
                
                if (beta <= alpha) break; // Élagage alpha-beta
            }
            return minScore;
        }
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
        // Retourne les coordonnées des pièces à retourner pour le joueur actuel
        return this.getPiecesToFlipForColor(row, col, this.currentPlayer);
    }

    getPiecesToFlipForColor(row, col, player) {
        // Retourne les coordonnées des pièces à retourner pour une couleur donnée
        const directions = [
            [-1, -1], [-1, 0], [-1, 1],
            [0, -1],           [0, 1],
            [1, -1],  [1, 0],  [1, 1]
        ];
        
        let piecesToFlip = [];
        const opponent = player === 'black' ? 'white' : 'black';
        
        for (const [dx, dy] of directions) {
            let tempPieces = [];
            let x = row + dx;
            let y = col + dy;
            
            while (x >= 0 && x < 8 && y >= 0 && y < 8) {
                if (this.board[x][y] === null) break;
                if (this.board[x][y] === player) {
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

    getHardAIMove() {
        if (this.validMoves.size === 0) return null;
        
        const moves = Array.from(this.validMoves).map(move => {
            const [row, col] = move.split(',').map(Number);
            return { row, col };
        });

        // Utiliser la même logique que l'IA Enhanced
        let bestMove = null;
        let bestScore = -Infinity;

        for (const move of moves) {
            const score = this.evaluateMoveMedium(move.row, move.col);
            if (score > bestScore) {
                bestScore = score;
                bestMove = move;
            }
        }

        return bestMove;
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
        
        // Initialize flag for first move
        this.shouldPlayFirstMove = false;
        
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
        
        // Add a special handler to detect when P2 has initialized and P1 should play first
        this.networkManager.onGameReady = (data) => {
            console.log('[Game] Game ready detected:', data);
            
            // This is called when P1 receives any signal that the game has started
            if (this.networkManager.role === 'P1' && this.shouldPlayFirstMove) {
                console.log('[Game] P1 detected game start - playing first move immediately');
                this.shouldPlayFirstMove = false; // Reset flag
                this.gameStatusMessageElement.textContent = "Game started! Black AI playing first move...";
                
                // Trigger P1's first move immediately
                setTimeout(() => {
                    this.makeNetworkAIMoveWithTimeout();
                }, 100);
            }
        };
        
        // Handle moves
        this.networkManager.on(1, this.onOpponentMoveReceived.bind(this));
        
        // Handle game over
        this.networkManager.on(2, this.onGameEnded.bind(this));
        
        // Handle FIRST MOVE TRIGGER for P1
        this.networkManager.on(-99, () => {
            console.log('[Game] FIRST MOVE TRIGGER RECEIVED - P1 playing immediately!');
            
            if (this.networkManager.role === 'P1' && this.gameMode === 'ia-vs-ia') {
                this.gameStatusMessageElement.textContent = "Game started! Black AI playing first move...";
                
                // Reset any flags and ensure proper state
                this.shouldPlayFirstMove = false;
                this.isNetworkAIThinking = false;
                this.clearNetworkAITimeout();
                
                // Trigger P1's first move IMMEDIATELY
                console.log('[Game] Triggering P1 first move NOW');
                setTimeout(() => {
                    this.makeNetworkAIMoveWithTimeout();
                }, 50); // Very short delay to ensure state is settled
            }
        });
        
        // Handle OK messages - this might indicate game initialization completed
        this.networkManager.on(-1, (data) => {
            console.log('[Game] Received OK/acknowledgment:', data);
            
            // If P1 receives any OK after role assignment, it might mean P2 initialized
            if (this.networkManager.role === 'P1' && this.shouldPlayFirstMove) {
                console.log('[Game] P1 detected possible game initialization via OK - triggering first move');
                this.shouldPlayFirstMove = false;
                this.gameStatusMessageElement.textContent = "Game started! Black AI playing first move...";
                
                setTimeout(() => {
                    this.makeNetworkAIMoveWithTimeout();
                }, 100);
            }
        });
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
                this.playerRoleElement.textContent = `Your role: ${role} (${role === 'P1' ? 'Black - Server' : 'White - Client'})`;
            }
            
            // FORCE IA vs IA MODE FOR ONLINE immediately
            this.gameMode = 'ia-vs-ia';
            console.log('FORCED IA vs IA mode for online game');
            
            if (role === 'P1') {
                // P1 (Black) - Server - Will play first when P2 initializes
                console.log("P1 (Black) role assigned - will play first move when P2 initializes");
                this.gameStatusMessageElement.textContent = `Role assigned: ${role} (Black). Waiting for client to initialize...`;
                const boardElement = document.getElementById('game-board');
                if (boardElement) {
                    boardElement.style.pointerEvents = 'none'; // Block human interaction
                }
                this.initGameButton.style.display = 'none';
                
                // Initialize board and prepare for first move
                this.initializeBoard();
                this.currentPlayer = 'black'; // Black starts
                document.getElementById('current-player').textContent = 'Black';
                this.updateValidMoves();
                
                // P1 will play first move when it receives any network activity indicating game started
                // We set up a trigger to wait for P2's initialization completion
                console.log("P1 ready to play first move when game starts");
                
                // Set a flag to indicate P1 should play when the game starts
                this.shouldPlayFirstMove = true;
                
            } else if (role === 'P2') {
                // P2 (White) - Client - NetworkManager already sent code 0
                console.log("P2 (White) role assigned - NetworkManager sent code 0, waiting for P1's first move");
                this.gameStatusMessageElement.textContent = `Role assigned: ${role} (White). Waiting for Black's first move...`;
                const boardElement = document.getElementById('game-board');
                if (boardElement) {
                    boardElement.style.pointerEvents = 'none'; // Wait for P1 first move
                }
                this.initGameButton.style.display = 'none';
                
                // Initialize board state
                this.initializeBoard();
                this.currentPlayer = 'black'; // Black starts
                document.getElementById('current-player').textContent = 'Black';
                this.updateValidMoves();
            }
        });
        
        this.networkManager.socket.on('game_ready', (data) => {
            const message = data.message;
            const role = data.role;
            console.log('Game ready received:', message, 'Role:', role);
            this.gameStatusMessageElement.textContent = message;

            if (!this.networkManager.role && role) {
                this.networkManager.role = role;
                if (this.playerRoleElement) {
                    this.playerRoleElement.textContent = `You are ${role}`;
                }
            }

            // Reset game state for both players
            this.initializeBoard();
            this.currentPlayer = 'black'; // Black always starts
            document.getElementById('current-player').textContent = 'Black';
            this.updateValidMoves();
            this.hasReceivedFirstMove = true;
            this.stopInitGameRetry();

            // FORCE IA vs IA MODE FOR ONLINE
            this.gameMode = 'ia-vs-ia';
            console.log('FORCED IA vs IA mode for online game');

            if (this.networkManager.role === 'P1') {
                // P1 (Black) commence - FORCE AI TRIGGER
                const boardElement = document.getElementById('game-board');
                if (boardElement) {
                    boardElement.style.pointerEvents = 'none'; // Block human interaction
                }
                this.gameStatusMessageElement.textContent = "IA vs IA - Black AI thinking...";
                this.initGameButton.style.display = 'none';
                
                // IMMEDIATE AI TRIGGER FOR P1
                console.log('P1 (Black) - FORCING IMMEDIATE AI MOVE');
                setTimeout(() => {
                    console.log('P1 AI TRIGGER FIRED');
                    this.makeNetworkAIMoveWithTimeout();
                }, 100);
            } else if (this.networkManager.role === 'P2') {
                // P2 (White) attend le premier coup de P1 (Black)
                const boardElement = document.getElementById('game-board');
                if (boardElement) {
                    boardElement.style.pointerEvents = 'none';
                }
                this.gameStatusMessageElement.textContent = "IA vs IA - Waiting for Black AI...";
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

    async onOpponentMoveReceived(move, playerWhoMadeTheMoveProtocol) { // playerWhoMadeTheMoveProtocol is 'B' or 'W'
        console.log(`[Game Event] Processing opponent's move. Move: ${move}, Made by: ${playerWhoMadeTheMoveProtocol}`);
        this.lastMoveTimestamp = Date.now();
        
        // IMPORTANT: Reset AI thinking state when we receive any move
        this.clearNetworkAITimeout();
        this.isNetworkAIThinking = false;
        
        this.hasReceivedFirstMove = true; // Mark that network activity is happening
        this.stopInitGameRetry(); // Stop retrying to initialize game if this was pending

        const opponentColor = playerWhoMadeTheMoveProtocol === 'B' ? 'black' : 'white';
        const opponentColorDisplay = playerWhoMadeTheMoveProtocol === 'B' ? 'Black' : 'White';

        if (move === 'NONE') {
            // Player passed - just switch turns
            console.log(`[Game Event] ${opponentColorDisplay} passed`);
            this.currentPlayer = this.currentPlayer === 'black' ? 'white' : 'black';
            this.gameStatusMessageElement.textContent = `${opponentColorDisplay} passed. It's ${this.currentPlayer}'s turn.`;
        } else {
            // Apply the actual move to the local board
            console.log(`[Game Event] Applying ${opponentColorDisplay} move: ${move}`);
            
            // Convert move notation (e.g., "D3") to coordinates
            const col = move.charCodeAt(0) - 65; // A=0, B=1, etc.
            const row = parseInt(move[1]) - 1;    // 1=0, 2=1, etc.
            
            // Force apply the move since server validated it
            this.board[row][col] = opponentColor;
            
            // Get pieces to flip for the opponent's move
            const flips = this.getPiecesToFlipForColor(row, col, opponentColor);
            for (const [flipRow, flipCol] of flips) {
                this.board[flipRow][flipCol] = opponentColor;
            }
            
            // Switch to next player
            this.currentPlayer = this.currentPlayer === 'black' ? 'white' : 'black';
            
            // Update UI
            this.renderBoard();
            this.updateScores();
            this.updateValidMoves();
            
            console.log(`[Game Event] Successfully applied move ${move} for ${opponentColorDisplay}`);
        }

        // Determine if it's the current client's turn (human or AI)
        const myPlayerColor = this.networkManager.role === 'P1' ? 'black' : 'white';
        const isMyTurnNow = this.currentPlayer === myPlayerColor;

        const boardElement = document.getElementById('game-board');
        if (isMyTurnNow) {
            if (this.validMoves.size > 0) {
                if (boardElement) boardElement.style.pointerEvents = 'none'; // Keep board blocked for AI vs AI
                this.gameStatusMessageElement.textContent = `${this.currentPlayer.toUpperCase()} AI thinking...`;
            } else {
                // No valid moves for me, but it's my turn (e.g., I must pass, or AI will send NONE)
                if (boardElement) boardElement.style.pointerEvents = 'none';
                this.gameStatusMessageElement.textContent = `No valid moves for ${this.currentPlayer}. AI will pass...`;
            }
        } else {
            // Not my turn
            if (boardElement) boardElement.style.pointerEvents = 'none';
            this.gameStatusMessageElement.textContent = `Waiting for ${this.currentPlayer.toUpperCase()} AI...`;
        }
        
        // Check for game over *after* all state is settled and UI reflects whose turn it is
        if (this.checkGameOver()) {
            console.log('[onOpponentMoveReceived] Game Over detected.');
            return; 
        }

        // AI vs AI logic: If it's our AI's turn now - IMMEDIATE TRIGGER
        if (this.gameMode === 'ia-vs-ia' && isMyTurnNow && this.validMoves.size > 0) {
            console.log(`[${this.currentPlayer.toUpperCase()} AI] FORCING IMMEDIATE AI TRIGGER! Valid moves: ${this.validMoves.size}`);
            // IMMEDIATE TRIGGER - NO DELAY
            this.makeNetworkAIMoveWithTimeout();
        } else if (this.gameMode === 'ia-vs-ia' && isMyTurnNow && this.validMoves.size === 0) {
            console.log(`[${this.currentPlayer.toUpperCase()} AI] No valid moves - sending NONE immediately`);
            // IMMEDIATE NONE SEND
            const playerProtocol = this.currentPlayer === 'black' ? 'B' : 'W';
            this.networkManager.sendMove('NONE', playerProtocol);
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
        
        console.log('[makeNetworkAIMove] STARTING AI CALCULATION FOR', this.currentPlayer.toUpperCase());
        this.isNetworkAIThinking = true;

        try {
            // Check if AI has any valid moves
            if (this.validMoves.size === 0) {
                console.log('[makeNetworkAIMove] No valid moves for', this.currentPlayer, '- sending NONE');
                const playerProtocol = this.currentPlayer === 'black' ? 'B' : 'W';
                this.networkManager.sendMove('NONE', playerProtocol);
                this.isNetworkAIThinking = false;
                this.clearNetworkAITimeout();
                return;
            }

            // Use the SIMPLEST AI for immediate response
            console.log('[makeNetworkAIMove] Getting random move for immediate response');
            const move = this.getRandomMove();

            if (move && this.isNetworkAIThinking) {
                const moveStr = String.fromCharCode(65 + move.col) + (move.row + 1).toString();
                const playerProtocol = this.currentPlayer === 'black' ? 'B' : 'W';
                console.log('[makeNetworkAIMove] SENDING MOVE IMMEDIATELY:', moveStr, 'for', this.currentPlayer);
                this.networkManager.sendMove(moveStr, playerProtocol);
                // Keep isNetworkAIThinking true until server responds
            } else {
                console.warn('[makeNetworkAIMove] No move generated');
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
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM chargé, initialisation du jeu...');
    othelloGame = new OthelloGame();
    window.othelloGame = othelloGame; // Rendre l'instance accessible globalement
});

// Gestion du thème
function toggleTheme() {
    const themeBtn = document.getElementById('theme-btn');
    const body = document.body;
    
    if (!body.hasAttribute('data-theme') || body.getAttribute('data-theme') === 'light') {
        body.setAttribute('data-theme', 'dark');
        if (themeBtn) themeBtn.textContent = '🌙 Thème';
    } else if (body.getAttribute('data-theme') === 'dark') {
        body.setAttribute('data-theme', 'custom');
        if (themeBtn) themeBtn.textContent = '🎨 Thème';
    } else {
        body.setAttribute('data-theme', 'light');
        if (themeBtn) themeBtn.textContent = '☀️ Thème';
    }
}

// Créer une instance globale du jeu quand le DOM est chargé
let othelloGame;
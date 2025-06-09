console.log('Chargement du jeu Othello...');

class OthelloGame {
    constructor() {
        console.log('Initialisation du jeu...');
        // Initialisation des propriétés de base
        this.board = Array(8).fill().map(() => Array(8).fill(null));
        this.currentPlayer = 'black';
        this.moveHistory = [];
        this.gameMode = 'pvp'; // Default to PvP
        this._mainMode = 'solo'; // Default to solo mode - use private property
        this.validMoves = new Set();
        this.isAIThinking = false;
        this.soundEnabled = true;
        this.networkManager = new NetworkManager();
        this.setupNetworkHandlers();
        this.isServer = false;
        this.gameEnded = false;
        this.gameEndedByOpponent = false; // ✅ Flag pour éviter la boucle de messages de fin
        this.gameEndedByUs = false; // ✅ Flag pour savoir si on a envoyé le message de fin
        this.lastMoveTimestamp = null;
        
        // AI move synchronization lock to prevent duplicate moves
        this.isCalculatingAIMove = false;
        
        // Voice recognition properties
        this.voiceEnabled = false;
        this.isListening = false;
        this.voiceLanguage = 'en-US'; // Default language
        
        // Get references to status elements
        this.playerRoleElement = document.getElementById('player-role');
        this.gameStatusMessageElement = document.getElementById('game-status-message');
        this.initGameButton = document.getElementById('init-game-btn');
        this.currentPlayerElement = document.getElementById('current-player');
        this.serverStatusElement = document.getElementById('server-status');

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

    // Getter and setter for mainMode with logging
    get mainMode() {
        return this._mainMode;
    }

    set mainMode(value) {
        console.log(`[DEBUG mainMode SETTER] Changing mainMode from ${this._mainMode} to ${value}`);
        console.trace(); // Show call stack
        this._mainMode = value;
    }

    initializeSounds() {
        // Créer des pools de sons pour permettre la lecture simultanée
        this.soundPools = {
            place: Array(3).fill().map(() => new Audio('/static/sounds/place.mp3')),
            flip: Array(2).fill().map(() => new Audio('/static/sounds/place.mp3')), // Utilise le même son pour l'instant
            gameOver: [new Audio('/static/sounds/game-over.mp3')],
            victory: [new Audio('/static/sounds/game-over.mp3')], // Utilise le même son pour l'instant
            tick: [new Audio('/static/sounds/place.mp3')], // Son de horloge/timer
            notification: [new Audio('/static/sounds/place.mp3')] // Notification générale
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
                // Ne pas forcer mainMode = 'solo' si on est en mode online
                if (this.mainMode !== 'online') {
                    this.mainMode = 'solo'; // S'assurer que mainMode est défini
                }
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
                // Ne pas forcer mainMode = 'solo' si on est en mode online
                if (this.mainMode !== 'online') {
                    this.mainMode = 'solo'; // S'assurer que mainMode est défini
                }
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
                // Ne pas forcer mainMode = 'solo' si on est en mode online
                if (this.mainMode !== 'online') {
                    this.mainMode = 'solo'; // S'assurer que mainMode est défini
                }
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
            // Vérifier s'il y a déjà un listener
            console.log('[setupEventListeners] Setting up board click handler');
            console.log('[setupEventListeners] Board element onclick:', boardElement.onclick);
            console.log('[setupEventListeners] Board element listeners (estimated):', boardElement.cloneNode ? 'exists' : 'none');
            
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

        // Voice recognition buttons
        const voiceBtn = document.getElementById('voice-btn');
        const stopVoiceBtn = document.getElementById('stop-voice-btn');
        
        if (voiceBtn) {
            voiceBtn.addEventListener('click', () => this.startVoiceRecognition());
        }
        
        if (stopVoiceBtn) {
            stopVoiceBtn.addEventListener('click', () => this.stopVoiceRecognition());
        }
        
        // Check voice recognition availability on startup
        this.checkVoiceAvailability();
    }

    setMainMode(mode) {
        console.log('[DEBUG setMainMode] Setting mainMode to:', mode);
        this.resetGame();
        
        if (mode === 'online') {
            // En mode online, NE PAS forcer l'IA - laisser l'utilisateur choisir
            this.gameMode = 'pvp'; // Par défaut PvP en ligne
            console.log('Online mode activated - Default to PvP');
        } else if (mode === 'ia-vs-ia') {
            this.gameMode = 'ia-vs-ia';
            this.currentPlayer = 'black';
            this.updateValidMoves();
            // Only start AI vs AI in solo mode, not in network mode
            if (this.mainMode === 'solo') {
                setTimeout(() => { this.runAIVsAIGame(); }, 500);
            }
        } else {
            this.gameMode = mode;
        }
        
        this.mainMode = mode;
        console.log('[DEBUG setMainMode] mainMode successfully set to:', this.mainMode);
        
        // Reset game state
        this.resetGame();
        
        // Update status message based on mode
        if (this.gameStatusMessageElement) {
            if (mode === 'online') {
                this.gameStatusMessageElement.textContent = "Online mode - Ready to connect";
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
        console.log(`[handleCellClick] CALLED at ${new Date().toLocaleTimeString()}`);
        console.log(`[handleCellClick] Stack trace:`, new Error().stack);
        
        // Logs de debug pour diagnostiquer le problème
        console.log('[DEBUG handleCellClick] mainMode:', this.mainMode, 'networkManager.isConnected:', this.networkManager?.isConnected);
        
        // PROTECTION ANTI-DOUBLE CLIC : Vérifier immédiatement si le plateau est déjà bloqué
        if (this.mainMode === 'online') {
            const boardElement = document.getElementById('game-board');
            if (boardElement && boardElement.style.pointerEvents === 'none') {
                console.log("[ANTI-DOUBLE] Click ignored - board already blocked");
                return;
            }
        }
        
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
            
            // Protection contre double envoi - bloquer le plateau immédiatement
            this.blockBoard();
            console.log("[ANTI-DOUBLE] Board blocked to prevent double moves");
            
            // EN MODE ONLINE : Appliquer le coup localement ET l'envoyer au serveur
            console.log('Avant coup (online mode):', JSON.parse(JSON.stringify(this.board)), 'currentPlayer:', this.currentPlayer);
            await this.executeMoveAndAnimate(row, col);
            
            // NE PAS changer de joueur localement en mode online - laisser le serveur gérer ça
            // Le changement se fera quand on recevra notre propre coup via onOpponentMoveReceived
            console.log('Après coup online, currentPlayer inchangé:', this.currentPlayer);
            this.updateValidMoves();
            
            // Envoyer le coup au réseau
            const move = String.fromCharCode(65 + col) + (row + 1).toString();
            const playerProtocol = localPlayerColor === 'black' ? 'B' : 'W';
            
            console.log(`[SENDING] Move ${move} as ${playerProtocol} to server`);
            this.networkManager.sendMove(move, playerProtocol);
            
            // Attendre le coup de l'adversaire
            this.gameStatusMessageElement.textContent = "Waiting for opponent...";
            // Le plateau reste bloqué jusqu'à ce qu'on reçoive le coup de l'adversaire
            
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
                return;
            } else {
                console.log(`No valid moves for ${this.currentPlayer}, passing turn to ${nextPlayer}`);
                this.currentPlayer = nextPlayer;
                document.getElementById('current-player').textContent =
                    this.currentPlayer === 'black' ? 'Black' : 'White';
                this.updateValidMoves();
                
                // 🎯 CORRECTION : Vérifier à nouveau la fin de partie après changement de joueur
                if (this.validMoves.size === 0) {
                    console.log("Game over: No valid moves after player switch.");
                    this.showGameOver();
                    this.unblockBoard();
                    return;
                }
            }
        }

        // Gestion du tour de l'IA en mode solo
        if (this.mainMode === 'solo' && this.gameMode.startsWith('ai-')) {
            // En mode IA, l'IA joue toujours contre l'humain
            // L'IA peut être n'importe quelle couleur selon le mode choisi
            console.log('Mode IA détecté, vérification si l\'IA doit jouer...');
            console.log('currentPlayer:', this.currentPlayer, 'validMoves:', this.validMoves.size);
            
            // Détermine qui est l'IA selon le mode
            let aiPlayerColor = 'white'; // Par défaut, l'IA joue les blancs
            
            // Si c'est le tour de l'IA et qu'elle a des coups valides
            if (this.currentPlayer === aiPlayerColor && this.validMoves.size > 0) {
                console.log('C\'est au tour de l\'IA, lancement du mouvement...');
                await this.makeAIMove();
                
                // 🎯 CORRECTION : Vérifier la fin de partie après le coup de l'IA
                if (this.checkGameOver()) {
                    console.log("Game over detected after AI move");
                    this.showGameOver();
                    this.unblockBoard();
                    return;
                }
            } else {
                console.log('Ce n\'est pas le tour de l\'IA ou pas de coups valides');
                
                // 🎯 CORRECTION : Si l'IA n'a pas de coups, vérifier la fin de partie
                if (this.currentPlayer === aiPlayerColor && this.validMoves.size === 0) {
                    console.log("AI has no moves, checking game over...");
                    if (this.checkGameOver()) {
                        this.showGameOver();
                        this.unblockBoard();
                        return;
                    }
                }
                
                this.unblockBoard();
            }
        } else if (this.mainMode === 'solo' && this.gameMode === 'ia-vs-ia') {
            // Ne rien faire ici, la boucle IA vs IA gère tout
            this.unblockBoard();
        } else {
            console.log('Mode non-IA, déblocage du plateau');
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
                    // Jouer le son de retournement après un petit délai
                    if (this.soundEnabled) {
                        setTimeout(() => this.playSound('flip'), 150);
                    }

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
            this.currentPlayer = this.currentPlayer === 'black' ? 'white' : 'black';
            document.getElementById('current-player').textContent = this.currentPlayer === 'black' ? 'Black' : 'White';
            this.updateValidMoves();

            // Vérifier si le joueur actuel a des coups valides
            if (this.validMoves.size === 0) {
                const nextPlayer = this.currentPlayer === 'black' ? 'white' : 'black';
                const nextPlayerMoves = this.getValidMovesForBoard(this.board, nextPlayer);
                if (nextPlayerMoves.length === 0) {
                    console.log("Game over: No valid moves for either player.");
                    this.showGameOver();
                } else {
                    console.log(`No valid moves for ${this.currentPlayer}, passing turn to ${nextPlayer}`);
                    this.currentPlayer = nextPlayer;
                    document.getElementById('current-player').textContent = this.currentPlayer === 'black' ? 'Black' : 'White';
                    this.updateValidMoves();
                    // Si c'est de nouveau le tour de l'IA, jouer automatiquement
                    if (nextPlayer === 'white' && this.validMoves.size > 0) {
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
            // Si l'IA n'a pas de coups valides, passer le tour
            this.currentPlayer = this.currentPlayer === 'black' ? 'white' : 'black';
            document.getElementById('current-player').textContent = this.currentPlayer === 'black' ? 'Black' : 'White';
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
        // ✅ Empêcher les appels multiples (protection anti-doublon)
        if (this.gameEnded) {
            console.log('[showGameOver] Game already ended, ignoring duplicate call');
            return;
        }
        this.gameEnded = true;
        
        // 🔧 FORCER la mise à jour de l'affichage avant le calcul final
        this.renderBoard();
        this.updateScores();
        
        const blackCount = this.countPieces('black');
        const whiteCount = this.countPieces('white');
        
        console.log(`[showGameOver] Final count - Black: ${blackCount}, White: ${whiteCount}`);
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
        
        // 🚀 ENVOYER LE MESSAGE DE FIN AU RÉSEAU si en mode online
        // MAIS seulement si on n'a pas déjà reçu un message de fin (éviter la boucle)
        if (this.mainMode === 'online' && this.networkManager && this.networkManager.isConnected && !this.gameEndedByOpponent) {
            console.log('[showGameOver] Sending game end message to network');
            const winner = blackCount > whiteCount ? 'B' : 
                          whiteCount > blackCount ? 'W' : 'NONE';
            this.networkManager.sendGameEnd(winner);
            
            // Marquer qu'on a envoyé le message de fin pour éviter de le renvoyer
            this.gameEndedByUs = true;
        }
        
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
        
        // Jouer le son de fin de partie avec victoire/défaite
        if (this.soundEnabled) {
            // Déterminer si c'est une victoire ou défaite pour le joueur
            const playerColor = this.networkManager?.role === 'P1' ? 'black' : 'white';
            const isPlayerWin = (blackCount > whiteCount && playerColor === 'black') || 
                               (whiteCount > blackCount && playerColor === 'white');
            
            if (this.mainMode === 'online' && isPlayerWin) {
                this.playSound('victory');
            } else {
                this.playSound('gameOver');
            }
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
        
        console.log("Game Over check:", { 
            isBoardFull, 
            noValidMoves, 
            blackMoves: blackMoves.length, 
            whiteMoves: whiteMoves.length,
            pieceCount: this.board.flat().filter(x => x !== null).length
        });
        
        // Si le plateau est plein ou aucun joueur n'a de coups valides, la partie est terminée
        // MAIS seulement si on a au moins joué quelques coups (plus de 4 pièces sur le plateau)
        const pieceCount = this.board.flat().filter(x => x !== null).length;
        const hasEnoughMoves = pieceCount > 4; // Au moins 1 coup de chaque côté après l'initialisation
        
        if ((isBoardFull || noValidMoves) && hasEnoughMoves) {
            console.log("Game Over confirmed:", { isBoardFull, noValidMoves, pieceCount });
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
        this.isCalculatingAIMove = false; // Reset AI calculation lock
        this.clearNetworkAITimeout();
        this.clearOpponentMonitoring();
        this.lastMoveTimestamp = null;
        this.gameEnded = false;
        this.gameEndedByOpponent = false; // ✅ Reset flags de fin de partie
        this.gameEndedByUs = false; // ✅ Reset flags de fin de partie
        this.hasSentMove = false; // Remettre le flag à false
        
        // Reset all state
        this.board = Array(8).fill().map(() => Array(8).fill(null));
        this.currentPlayer = 'black';
        this.moveHistory = [];
        this.validMoves = new Set();
        
        // Reinitialize game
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

    async showHint() {
        if (this.validMoves.size === 0) return;

        try {
            // ✅ Utiliser l'API serveur pour les hints au lieu de l'IA JavaScript locale
            const response = await fetch('/api/game/hint', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    difficulty: 'hard'  // Utiliser l'IA difficile pour les hints
                })
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();

            if (data.success && data.hint) {
                // Convertir la notation (ex: "D3") en coordonnées
                const col = data.hint.charCodeAt(0) - 65; // A=0, B=1, etc.
                const row = parseInt(data.hint[1]) - 1;    // 1=0, 2=1, etc.

                // Mettre en évidence le meilleur coup
                const cell = document.querySelector(`[data-row="${row}"][data-col="${col}"]`);
                if (cell) {
                    cell.classList.add('hint');
                    setTimeout(() => {
                        cell.classList.remove('hint');
                    }, 1500);
                }
            } else {
                console.log('Aucun hint disponible');
            }
        } catch (error) {
            console.error('Erreur lors de la récupération du hint:', error);
            // Fallback vers la méthode locale en cas d'erreur
            const bestMove = this.getHardAIMove();
            if (bestMove) {
                const cell = document.querySelector(`[data-row="${bestMove.row}"][data-col="${bestMove.col}"]`);
                if (cell) {
                    cell.classList.add('hint');
                    setTimeout(() => {
                        cell.classList.remove('hint');
                    }, 1500);
                }
            }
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
        
        // Protocol-agnostic handlers - these should work with ANY TCP Othello server
        
        // Handle any -1 responses (but don't rely on them for role assignment)
        this.networkManager.on(-1, (data) => {
            console.log('[Game] Received -1 response (ignoring for role assignment):', data);
            // Role is now determined by connection type (server vs client)
        });
        
        // Handle moves (standard TCP protocol)
        this.networkManager.on(1, (move, player) => {
            this.onOpponentMoveReceived(move, player);
        });
        
        // Handle game over (standard TCP protocol)
        this.networkManager.on(2, (winner) => {
            this.onGameEnded(winner);
        });
        
        // Handle opponent resign (standard TCP protocol)
        this.networkManager.on(3, () => {
            this.onOpponentResigned();
        });
        
        // Handle timeout (standard TCP protocol)
        this.networkManager.on(4, () => {
            this.onOpponentClaimedTimeout();
        });
        
        // Handle server errors (standard TCP protocol)
        this.networkManager.on(-2, () => {
            this.onInternalError();
        });
        
        this.networkManager.on(-3, () => {
            this.onIllegalMove();
        });
        
        this.networkManager.on(-5, () => {
            this.onMessageMisunderstood();
        });
        
        this.networkManager.on(-6, (move, player) => {
            this.onMoveLost(move, player);
        });
        
        this.networkManager.on(-7, () => {
            this.onGameAborted();
        });
    }

    // --- Network Callbacks as class methods ---
    async onOpponentMoveReceived(move, playerWhoMadeTheMoveProtocol) {
        console.log(`[Game Event] Processing move. Move: ${move}, Made by: ${playerWhoMadeTheMoveProtocol}`);
        
        // ✅ PROTECTION : Ne pas traiter ses propres coups
        const myProtocolColor = this.networkManager.role === 'P1' ? 'B' : 'W';
        if (playerWhoMadeTheMoveProtocol === myProtocolColor) {
            console.log(`[Game Event] IGNORING own move: ${move} by ${playerWhoMadeTheMoveProtocol} (I am ${myProtocolColor})`);
            return; // Ignorer ses propres coups
        }
        
        this.lastMoveTimestamp = Date.now();

        const moveColor = playerWhoMadeTheMoveProtocol === 'B' ? 'black' : 'white';
        const moveColorDisplay = playerWhoMadeTheMoveProtocol === 'B' ? 'Black' : 'White';
        
        console.log(`[Game Event] ${moveColorDisplay} move received: ${move}`);

        if (move === 'NONE') {
            // Player passed - just update display
            console.log(`[Game Event] ${moveColorDisplay} passed`);
            this.gameStatusMessageElement.textContent = `${moveColorDisplay} passed.`;
        } else {
            // Apply the actual move to the local board
            console.log(`[Game Event] Applying ${moveColorDisplay} move: ${move}`);
            
            // Convert move notation (e.g., "D3") to coordinates
            const col = move.charCodeAt(0) - 65; // A=0, B=1, etc.
            const row = parseInt(move[1]) - 1;    // 1=0, 2=1, etc.
            
            // Apply the move since server validated it
            this.board[row][col] = moveColor;
            
            // Get pieces to flip for the move
            const flips = this.getPiecesToFlipForColor(row, col, moveColor);
            for (const [flipRow, flipCol] of flips) {
                this.board[flipRow][flipCol] = moveColor;
            }
            
            console.log(`[Game Event] Successfully applied move ${move} for ${moveColorDisplay}`);
        }

        // Update UI
        this.renderBoard();
        this.updateScores();
        
        // Switch to next player
        const playerWhoJustMoved = playerWhoMadeTheMoveProtocol === 'B' ? 'black' : 'white';
        this.currentPlayer = playerWhoJustMoved === 'black' ? 'white' : 'black';
        
        console.log(`[DEBUG PLAYER] ${playerWhoJustMoved} just played, now currentPlayer: ${this.currentPlayer}`);
        
        document.getElementById('current-player').textContent = this.currentPlayer === 'black' ? 'Black' : 'White';
        this.updateValidMoves();

        // Determine if it's our turn based on role
        const myPlayerColor = this.networkManager.role === 'P1' ? 'black' : 'white';
        const isMyTurnNow = this.currentPlayer === myPlayerColor;
        
        console.log(`[DEBUG TURN] My role: ${this.networkManager.role}, My color: ${myPlayerColor}, Current: ${this.currentPlayer}, My turn: ${isMyTurnNow}`);

        // Update UI based on turn
        if (isMyTurnNow && this.validMoves.size > 0) {
            console.log(`[TURN] It's my turn - unblocking board`);
            this.unblockBoard();
            this.gameStatusMessageElement.textContent = "Your turn!";
        } else if (!isMyTurnNow) {
            console.log(`[TURN] Not my turn - keeping board blocked`);
            this.gameStatusMessageElement.textContent = `Waiting for ${this.currentPlayer.toUpperCase()}...`;
        }
        
        // Check for game over AVEC DÉLAI pour éviter d'envoyer trop vite
        setTimeout(() => {
            if (this.checkGameOver()) {
                console.log('[onOpponentMoveReceived] Game Over detected (after delay).');
                this.showGameOver();
                return; 
            }
        }, 100); // ✅ Petit délai pour laisser le temps à l'adversaire de traiter

        // AI vs AI logic: If it's our turn and IA mode - TRIGGER AI immediately
        if (this.gameMode === 'ia-vs-ia' && isMyTurnNow) {
            console.log(`[IA TRIGGER] Starting AI move - gameMode: ${this.gameMode}, isMyTurnNow: ${isMyTurnNow}, validMoves: ${this.validMoves.size}`);
            
            // Small delay to let UI update
            setTimeout(() => {
                if (this.gameMode === 'ia-vs-ia' && this.currentPlayer === myPlayerColor) {
                    this.makeNetworkAIMove();
                }
            }, 500);
        }
    }

    onGameEnded(winner) {
        console.log('[Network Callback] onGameEnded - Final game state processing', winner);
        
        // Marquer la partie comme terminée par l'adversaire
        this.gameEnded = true;
        this.gameEndedByOpponent = true; // ✅ Éviter la boucle dans showGameOver
        
        // 🚀 PROTOCOLE : Envoyer "-1" pour confirmer la réception du message de fin
        if (this.networkManager && this.networkManager.isConnected) {
            console.log('[onGameEnded] Sending -1 confirmation for game end');
            this.networkManager.sendOK(); // Send -1 acknowledgment
        }
        
        // Nettoyer tous les timers et états liés à l'IA
        this.clearNetworkAITimeout();
        this.clearOpponentMonitoring();
        this.isNetworkAIThinking = false;
        
        // Force a final board and score update to ensure we have the latest state
        this.renderBoard();
        this.updateScores();
        console.log('[onGameEnded] Final scores - Black:', this.countPieces('black'), 'White:', this.countPieces('white'));
        
        // Show the game over message after ensuring UI is updated - increased delay for final move visibility
        setTimeout(() => {
            // Force another render to be absolutely sure
            this.renderBoard();
            this.updateScores();
            
            let message = 'Game Over. ';
            if (winner === 'B') message += 'Black wins!';
            else if (winner === 'W') message += 'White wins!';
            else if (winner === 'NONE') message += 'It\'s a draw!';
            else if (winner === 'ABORTED') message += 'Game aborted.';
            else message += `Unknown outcome: ${winner}`;
            this.gameStatusMessageElement.textContent = message;
            
            // Don't call showGameOver() again here since onGameEnded means the game was ended remotely
            // Just update UI and disconnect after a delay
            setTimeout(() => {
                if (this.networkManager) {
                    this.networkManager.disconnect();
                }
            }, 2000); // Disconnect after 2 seconds to let user see the result
            
        }, 500); // Increased delay to ensure final move is visible
        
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
        this.gameStatusMessageElement.textContent = "Opponent claimed timeout. Retrying move...";
        
        // 🚀 TIMEOUT : Relancer l'IA si c'est notre tour
        if (this.gameMode === 'ia-vs-ia') {
            const localPlayerColor = this.networkManager.role === 'P1' ? 'black' : 'white';
            if (this.currentPlayer === localPlayerColor && this.validMoves.size > 0) {
                console.log('[onOpponentClaimedTimeout] Retrying AI move after timeout...');
                
                // Débloquer l'IA au cas où elle serait bloquée
                this.isCalculatingAIMove = false;
                
                setTimeout(() => {
                    if (this.gameMode === 'ia-vs-ia' && this.currentPlayer === localPlayerColor) {
                        this.makeNetworkAIMove();
                    }
                }, 1000); // 1 seconde de délai avant de relancer
            }
        }
    }

    onOK() {
        console.log('[Network Callback] onOK - Note: -1 confirmations for moves no longer exist in new protocol');
        this.networkManager.log('Server responded OK (-1)', 'success');
        // ANCIEN PROTOCOLE: this.blockBoard() - mais maintenant les confirmations -1 pour coups n'existent plus
        // Le plateau ne doit être bloqué QUE lors de l'envoi de son propre coup
        // et débloqué lors de la réception du coup adverse
        console.log('[onOK] Ignoring -1 response as per new protocol - no action taken');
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
        console.log('[Network Callback] onIllegalMove (-3)');
        
        this.networkManager.log('Server reported Illegal Move (-3)', 'warning');
        this.gameStatusMessageElement.textContent = "Illegal move detected. Restoring board state...";
        
        // ROLLBACK: Restore board state to before the rejected move
        if (this.lastBoardState && this.lastCurrentPlayer) {
            console.log('[onIllegalMove] ROLLBACK: Restoring board state before rejected move');
            this.board = this.lastBoardState.map(row => [...row]);
            this.currentPlayer = this.lastCurrentPlayer;
            
            // Update UI
            this.renderBoard();
            this.updateScores();
            this.updateValidMoves();
            document.getElementById('current-player').textContent = this.currentPlayer === 'black' ? 'Black' : 'White';
            
            console.log('[onIllegalMove] Board state restored successfully');
        }
        
        // For AI vs AI mode, retry after a short delay
        if (this.gameMode === 'ia-vs-ia') {
            const localPlayerColor = this.networkManager.role === 'P1' ? 'black' : 'white';
            if (this.currentPlayer === localPlayerColor && this.validMoves.size > 0) {
                console.log('[onIllegalMove] Retrying AI move after rollback...');
                setTimeout(() => {
                    if (this.gameMode === 'ia-vs-ia' && this.currentPlayer === localPlayerColor) {
                        this.makeNetworkAIMove();
                    }
                }, 1000);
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
        
        // 🚫 EN MODE ONLINE : Cette boucle NE DOIT PAS tourner - l'IA réseau gère les coups
        if (this.mainMode === 'online') {
            console.log('[runAIVsAIGame] STOPPED - Mode online détecté, utiliser makeNetworkAIMove() au lieu de cette boucle');
            return;
        }
        if (this.validMoves.size === 0) {
            // Passer le tour si aucun coup valide
            this.currentPlayer = this.currentPlayer === 'black' ? 'white' : 'black';
            this.updateValidMoves();
            if (this.validMoves.size === 0) {
                this.showGameOver();
                return;
            }
        }
        
        // 🚀 CORRECTION : Utiliser l'IA C au lieu de EnhancedAI JavaScript
        try {
            console.log(`🚀 IA vs IA: Calcul du coup avec l'IA C pour ${this.currentPlayer}`);
            
            // Appeler l'endpoint Flask pour obtenir une suggestion de son serveur local
            const response = await fetch('/api/game/ai-suggestion', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    difficulty: 'hard',
                    board_state: this.board,
                    current_player: this.currentPlayer
                })
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            
            if (data.success && data.move_coords) {
                console.log(`✅ IA C a calculé le coup: ${data.move} (${data.move_coords.row}, ${data.move_coords.col})`);
                
                // Appliquer le coup localement
                await this.executeMoveAndAnimate(data.move_coords.row, data.move_coords.col);
                this.renderBoard();
                
                // Changer de joueur pour le prochain coup
                this.currentPlayer = this.currentPlayer === 'black' ? 'white' : 'black';
                document.getElementById('current-player').textContent = this.currentPlayer === 'black' ? 'Black' : 'White';
                this.updateValidMoves();
                
                // Continuer la boucle IA vs IA
                setTimeout(() => { this.runAIVsAIGame(); }, 800);  // Délai pour voir le coup
            } else {
                console.error('Erreur de l\'IA C:', data.message);
                // Fallback vers l'ancienne méthode en cas d'erreur
                this.runAIVsAIGameFallback();
            }
        } catch (error) {
            console.error('Erreur lors de l\'appel à l\'IA C:', error);
            // Fallback vers l'ancienne méthode en cas d'erreur
            this.runAIVsAIGameFallback();
        }
    }
    
    // 🔄 Méthode de fallback avec l'ancienne logique JavaScript
    async runAIVsAIGameFallback() {
        console.log('🔄 Fallback vers l\'IA JavaScript');
        
        // IA JavaScript joue pour la couleur courante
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

    startAsServer() {
        this.isServer = true;
        this.networkManager.connect(true).then(() => {
            console.log("Connected as server (P1 - Black)");
            
            // Set role for server
            this.networkManager.role = 'P1';
            if (this.playerRoleElement) {
                this.playerRoleElement.textContent = `Your role: P1 (Black)`;
            }
            
            // Initialize game state
            this.initializeBoard();
            this.currentPlayer = 'black'; // Black always starts
            document.getElementById('current-player').textContent = 'Black';
            this.updateValidMoves();
            
            // Update status based on game mode
            if (this.gameMode === 'ia-vs-ia') {
                this.gameStatusMessageElement.textContent = "P1 (Black AI) - Waiting for P2 and game initialization...";
            } else {
                this.gameStatusMessageElement.textContent = "P1 (Black Player) - Waiting for client connection...";
            }
            
            if (this.serverStatusElement) {
                this.serverStatusElement.textContent = "Server (Black)";
            }
            
            console.log('Server started with game mode:', this.gameMode);
            
            // 🚀 Listen for game initialization signal from Flask (via WebSocket)
            this.networkManager.wsSocket.on('game_initialized', (data) => {
                console.log('🎯 [GAME INITIALIZED] Received signal from Flask:', data);
                if (this.gameMode === 'ia-vs-ia') {
                    console.log('🚀 [GAME INITIALIZED] Starting first AI move as Browser Server (P1/Black)');
                    this.gameStatusMessageElement.textContent = "Game initialized - Server (P1/Black AI) starting...";
                    
                    setTimeout(() => {
                        if (this.currentPlayer === 'black' && this.gameMode === 'ia-vs-ia') {
                            this.makeNetworkAIMove();
                        }
                    }, 500);
                } else {
                    this.gameStatusMessageElement.textContent = "Game initialized - Your turn to play!";
                }
            });
        }).catch(error => {
            console.error("Failed to start as server:", error);
            this.gameStatusMessageElement.textContent = "Failed to start as server. Please try again.";
        });
    }

    startAsClient() {
        this.isServer = false;
        this.networkManager.connect(false).then(() => {
            console.log("Connected as client (P2 - White)");
            
            // Set role for client
            this.networkManager.role = 'P2';
            if (this.playerRoleElement) {
                this.playerRoleElement.textContent = `Your role: P2 (White)`;
            }
            
            // Initialize game state
            this.initializeBoard();
            this.currentPlayer = 'black'; // Black always starts
            document.getElementById('current-player').textContent = 'Black';
            this.updateValidMoves();
            
            // Update status based on game mode
            if (this.gameMode === 'ia-vs-ia') {
                this.gameStatusMessageElement.textContent = "P2 (White AI) - Waiting for Black's first move...";
            } else {
                this.gameStatusMessageElement.textContent = "P2 (White Player) - Waiting for Black's first move...";
            }
            
            if (this.serverStatusElement) {
                this.serverStatusElement.textContent = "Client (White)";
            }
            
            console.log('Client connected with game mode:', this.gameMode);
            
            // As P2 (client), ALWAYS send init game message to start the game
            console.log("🔥 [DEBUG P2] Connected as P2 (White) - Will send init game after delay");
            console.log("🔥 [DEBUG P2] Current game mode:", this.gameMode);
            console.log("🔥 [DEBUG P2] NetworkManager state:", {
                isConnected: this.networkManager?.isConnected,
                hasWsSocket: !!this.networkManager?.wsSocket,
                role: this.networkManager?.role
            });
            setTimeout(() => {
                console.log("🔥 [DEBUG P2] TIMEOUT TRIGGERED - About to send init game message");
                console.log("🔥 [DEBUG P2] NetworkManager connected:", this.networkManager?.isConnected);
                console.log("🔥 [DEBUG P2] NetworkManager wsSocket exists:", !!this.networkManager?.wsSocket);
                console.log("🔥 [DEBUG P2] NetworkManager role:", this.networkManager?.role);
                
                if (!this.networkManager?.isConnected) {
                    console.error("🔥 [DEBUG P2] ERROR: NetworkManager not connected!");
                    return;
                }
                
                if (!this.networkManager?.wsSocket) {
                    console.error("🔥 [DEBUG P2] ERROR: NetworkManager wsSocket doesn't exist!");
                    return;
                }
                
                this.gameStatusMessageElement.textContent = "Initializing game...";
                console.log("🔥 [DEBUG P2] Calling sendInitGame() now...");
                this.networkManager.sendInitGame();
                console.log("🔥 [DEBUG P2] sendInitGame() call completed");
            }, 3000); // Wait 3 seconds to ensure both players are connected
            
        }).catch(error => {
            console.error("Failed to start as client:", error);
            this.gameStatusMessageElement.textContent = "Failed to connect to server. Please check the server address and try again.";
        });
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
        
        const localPlayerColor = this.networkManager.role === 'P1' ? 'black' : 'white';
        if (this.currentPlayer !== localPlayerColor) {
            console.log('[makeNetworkAIMove] Not my turn according to currentPlayer.', 'currentPlayer:', this.currentPlayer, 'localPlayerColor:', localPlayerColor);
            return;
        }
        
        // Check if AI move calculation is already in progress
        if (this.isCalculatingAIMove) {
            console.log('[makeNetworkAIMove] AI move calculation already in progress, skipping to prevent duplicate moves');
            return;
        }
        
        // Set the lock to prevent simultaneous AI calculations
        this.isCalculatingAIMove = true;
        console.log('[makeNetworkAIMove] STARTING AI CALCULATION FOR', this.currentPlayer.toUpperCase());

        // Save board state for potential rollback
        this.lastBoardState = this.board.map(row => [...row]);
        this.lastCurrentPlayer = this.currentPlayer;
        
        this.updateValidMoves();
        console.log('[makeNetworkAIMove] Updated valid moves, count:', this.validMoves.size);


        try {
            // Check if AI has any valid moves
            if (this.validMoves.size === 0) {
                console.log('[makeNetworkAIMove] No valid moves for', this.currentPlayer, '- sending NONE');
                const playerProtocol = this.currentPlayer === 'black' ? 'B' : 'W';
                this.networkManager.sendMove('NONE', playerProtocol);
                return;
            }

            // 🚀 CORRECTION : Utiliser l'IA C au lieu de getRandomMove()
            console.log('[makeNetworkAIMove] Using C AI for network move calculation');
            
            // Appeler l'endpoint Flask pour obtenir une suggestion de son serveur local
            // 🔧 ENVOYER LE BOARD STATE ACTUEL pour éviter la désynchronisation
            const response = await fetch('/api/game/ai-suggestion', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    difficulty: 'hard',
                    current_player: this.currentPlayer,
                    board_state: this.board, // ✅ Envoyer le board state actuel
                    game_mode: 'solo' // ✅ Utiliser mode solo pour forcer l'usage du board_state
                }),
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            
            if (data.success && data.move) {
                const moveStr = data.move;  // Le serveur retourne déjà la notation (ex: "D3")
                const playerProtocol = this.currentPlayer === 'black' ? 'B' : 'W';
                
                // Final check it's still our turn right before sending
                if (this.currentPlayer === localPlayerColor) {
                    console.log('[makeNetworkAIMove] APPLYING and SENDING C AI MOVE:', moveStr, 'for', this.currentPlayer);
                    
                    // Apply the move locally before sending
                    const col = moveStr.charCodeAt(0) - 65; // A=0, B=1, etc.
                    const row = parseInt(moveStr[1]) - 1;    // 1=0, 2=1, etc.
                    
                    // Apply move to local board
                    this.board[row][col] = this.currentPlayer;
                    
                    // Get pieces to flip
                    const flips = this.getPiecesToFlipForColor(row, col, this.currentPlayer);
                    for (const [flipRow, flipCol] of flips) {
                        this.board[flipRow][flipCol] = this.currentPlayer;
                    }
                    
                    // Update UI immediately
                    this.renderBoard();
                    this.updateScores();
                    
                    // DON'T switch currentPlayer here - let onOpponentMoveReceived handle turn management
                    // this.currentPlayer will be managed by the network protocol flow
                    console.log('[makeNetworkAIMove] Local move applied (no turn switch), now sending to server');
                    this.networkManager.sendMove(moveStr, playerProtocol);
                } else {
                    console.log('[makeNetworkAIMove] Turn changed while calculating, aborting move');
                }
            } else {
                console.warn('[makeNetworkAIMove] C AI failed, falling back to random move');
                // Fallback vers random move basé sur le board state ACTUEL
                this.updateValidMoves(); // ✅ Recalculer les coups valides sur le board actuel
                const move = this.getRandomMove();
                if (move) {
                    const moveStr = String.fromCharCode(65 + move.col) + (move.row + 1).toString();
                    const playerProtocol = this.currentPlayer === 'black' ? 'B' : 'W';
                    
                    if (this.currentPlayer === localPlayerColor) {
                        console.log('[makeNetworkAIMove] APPLYING and SENDING FALLBACK MOVE:', moveStr, 'for', this.currentPlayer);
                        
                        // Apply the move locally before sending
                        const col = moveStr.charCodeAt(0) - 65; // A=0, B=1, etc.
                        const row = parseInt(moveStr[1]) - 1;    // 1=0, 2=1, etc.
                        
                        // Apply move to local board
                        this.board[row][col] = this.currentPlayer;
                        
                        // Get pieces to flip
                        const flips = this.getPiecesToFlipForColor(row, col, this.currentPlayer);
                        for (const [flipRow, flipCol] of flips) {
                            this.board[flipRow][flipCol] = this.currentPlayer;
                        }
                        
                        // Update UI immediately
                        this.renderBoard();
                        this.updateScores();
                        
                        // DON'T switch currentPlayer here - let onOpponentMoveReceived handle turn management
                        this.networkManager.sendMove(moveStr, playerProtocol);
                    }
                }
            }
        } catch (error) {
            console.error('[makeNetworkAIMove] Error during C AI calculation:', error);
            
            // Fallback vers random move en cas d'erreur basé sur le board state ACTUEL
            console.log('[makeNetworkAIMove] Using random move fallback due to error');
            this.updateValidMoves(); // ✅ Recalculer les coups valides sur le board actuel
            const move = this.getRandomMove();
            if (move) {
                const moveStr = String.fromCharCode(65 + move.col) + (move.row + 1).toString();
                const playerProtocol = this.currentPlayer === 'black' ? 'B' : 'W';
                
                const localPlayerColor = this.networkManager.role === 'P1' ? 'black' : 'white';
                if (this.currentPlayer === localPlayerColor) {
                    console.log('[makeNetworkAIMove] APPLYING and SENDING ERROR FALLBACK MOVE:', moveStr, 'for', this.currentPlayer);
                    
                    // Apply the move locally before sending
                    const col = moveStr.charCodeAt(0) - 65; // A=0, B=1, etc.
                    const row = parseInt(moveStr[1]) - 1;    // 1=0, 2=1, etc.
                    
                    // Apply move to local board
                    this.board[row][col] = this.currentPlayer;
                    
                    // Get pieces to flip
                    const flips = this.getPiecesToFlipForColor(row, col, this.currentPlayer);
                    for (const [flipRow, flipCol] of flips) {
                        this.board[flipRow][flipCol] = this.currentPlayer;
                    }
                    
                    // Update UI immediately
                    this.renderBoard();
                    this.updateScores();
                    
                    // DON'T switch currentPlayer here - let onOpponentMoveReceived handle turn management
                    this.networkManager.sendMove(moveStr, playerProtocol);
                }
            }
        } finally {
            // Always release the lock, even if an error occurred
            this.isCalculatingAIMove = false;
            console.log('[makeNetworkAIMove] AI calculation lock released');
        }
    }

    clearNetworkAITimeout() {
        // Function kept for compatibility but no longer needed
    }

    startOpponentMonitoring() {
        // Function kept for compatibility but no longer needed
    }

    clearOpponentMonitoring() {
        // Function kept for compatibility but no longer needed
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

    // ===== VOICE RECOGNITION METHODS =====
    
    async checkVoiceAvailability() {
        try {
            const response = await fetch('/api/voice/status');
            const data = await response.json();
            
            const voiceBtn = document.getElementById('voice-btn');
            const stopVoiceBtn = document.getElementById('stop-voice-btn');
            
            if (data.available) {
                console.log('✅ Offline voice recognition available');
                if (voiceBtn) {
                    voiceBtn.style.opacity = '1';
                    voiceBtn.title = data.message;
                }
                if (stopVoiceBtn) stopVoiceBtn.style.opacity = '1';
            } else {
                console.log('❌ Voice recognition not available:', data.message);
                if (voiceBtn) {
                    voiceBtn.style.opacity = '0.5';
                    voiceBtn.title = data.message;
                }
                if (stopVoiceBtn) {
                    stopVoiceBtn.style.opacity = '0.5';
                    stopVoiceBtn.title = data.message;
                }
            }
        } catch (error) {
            console.error('Error checking voice availability:', error);
        }
    }
    
    async startVoiceRecognition() {
        if (this.isListening) {
            console.log('Already listening...');
            return;
        }
        
        // Check if it's the player's turn
        if (this.mainMode === 'online') {
            const myRole = this.networkManager?.role;
            const myColor = myRole === 'P1' ? 'black' : 'white';
            if (this.currentPlayer !== myColor) {
                this.updateStatus("⚠️ It's not your turn!");
                return;
            }
        }
        
        this.isListening = true;
        this.updateVoiceButtons();
        
        // Update status
        this.updateStatus("🎤 Listening (offline)... Say coordinates clearly: 'C3', 'E5'");
        
        try {
            const response = await fetch('/api/voice/listen', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    language: this.voiceLanguage,
                    timeout: 8
                })
            });
            
            const data = await response.json();
            
            if (data.success) {
                console.log(`🎤 Voice move recognized (offline): ${data.notation} (${data.row}, ${data.col})`);
                this.updateStatus(`🎤 Recognized (offline): ${data.notation}`);
                
                // Execute the move
                await this.executeVoiceMove(data.row, data.col);
            } else {
                console.log('❌ Voice recognition failed:', data.message);
                this.updateStatus(`❌ ${data.message}`);
            }
        } catch (error) {
            console.error('Voice recognition error:', error);
            this.updateStatus('❌ Voice recognition error - check audio permissions');
        } finally {
            this.isListening = false;
            this.updateVoiceButtons();
        }
    }
    
    stopVoiceRecognition() {
        if (!this.isListening) return;
        
        this.isListening = false;
        this.updateVoiceButtons();
        this.updateStatus("🔇 Voice recognition stopped");
        console.log('Voice recognition stopped by user');
    }
    
    updateVoiceButtons() {
        const voiceBtn = document.getElementById('voice-btn');
        const stopVoiceBtn = document.getElementById('stop-voice-btn');
        
        if (voiceBtn) {
            if (this.isListening) {
                voiceBtn.innerHTML = '🔴 Listening...';
                voiceBtn.style.backgroundColor = '#ff4444';
                voiceBtn.style.color = 'white';
            } else {
                voiceBtn.innerHTML = '🎤 Voix';
                voiceBtn.style.backgroundColor = '';
                voiceBtn.style.color = '';
            }
        }
        
        if (stopVoiceBtn) {
            stopVoiceBtn.style.display = this.isListening ? 'inline-block' : 'none';
        }
    }
    
    async executeVoiceMove(row, col) {
        // Simulate a click on the board
        const cell = document.querySelector(`[data-row="${row}"][data-col="${col}"]`);
        if (cell) {
            // Create a fake click event
            const fakeEvent = {
                target: cell,
                preventDefault: () => {},
                stopPropagation: () => {}
            };
            
            await this.handleCellClick(fakeEvent);
        } else {
            console.error('Cell not found for voice move:', row, col);
            this.updateStatus('❌ Invalid move coordinates');
        }
    }
    
    updateStatus(message) {
        const statusElement = document.getElementById('status-message') || 
                             document.getElementById('game-status-message');
        if (statusElement) {
            statusElement.textContent = message;
        }
    }
}

// Démarrer le jeu lorsque la page est chargée
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM chargé, initialisation du jeu...');
    
    // Vérifier si une instance existe déjà (créée par online_game.html)
    if (window.game) {
        console.log('Instance de jeu déjà existante (window.game), utilisation de celle-ci');
        othelloGame = window.game;
        window.othelloGame = othelloGame; // Compatibilité
    } else if (window.othelloGame) {
        console.log('Instance de jeu déjà existante (window.othelloGame), utilisation de celle-ci');
        othelloGame = window.othelloGame;
    } else {
        console.log('Création nouvelle instance de jeu');
        othelloGame = new OthelloGame();
        window.othelloGame = othelloGame; // Rendre l'instance accessible globalement
        window.game = othelloGame; // Compatibilité
    }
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
    } else if (body.getAttribute('data-theme') === 'custom') {
        body.setAttribute('data-theme', 'neon');
        if (themeBtn) themeBtn.textContent = '💚 Thème';
    } else {
        body.setAttribute('data-theme', 'light');
        if (themeBtn) themeBtn.textContent = '☀️ Thème';
    }
}

// Créer une instance globale du jeu quand le DOM est chargé
let othelloGame;
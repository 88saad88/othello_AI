class NetworkManager {
    constructor() {
        this.socket = null;
        this.isConnected = false;
        this.role = null;  // 'P1' or 'P2'
        this.isServer = false; // Nouvelle propriété pour indiquer si on est serveur
        this.onMoveReceived = null;
        this.onGameEnd = null;
        this.onError = null;
        this.onRoleAssigned = null;
        this.onGameInitiated = null; // New handler for code 0 response
        this.onGameReady = null; // New handler for 'game_ready' event from server
        this.onServerStatusChanged = null; // Nouveau handler pour le changement de statut serveur

        // Get communication log element
        this.commsLogElement = document.getElementById('comms-log');
    }

    log(message, type = 'info') {
        if (this.commsLogElement) {
            const logEntry = document.createElement('div');
            logEntry.textContent = `[${new Date().toLocaleTimeString()}] [${type.toUpperCase()}] ${message}`;
            this.commsLogElement.appendChild(logEntry);
            // Auto-scroll to the latest message
            this.commsLogElement.scrollTop = this.commsLogElement.scrollHeight;
        }
        console.log(`[Comms Log] [${type.toUpperCase()}] ${message}`);
    }

    connect(isServer = false) {
        // Prevent multiple connections
        if (this.socket && this.socket.connected) {
            this.log('Already connected to server', 'info');
            return;
        }

        this.isServer = isServer;
        // En local, on utilise toujours localhost
        const serverUrl = 'http://localhost:4321';
        this.socket = io(serverUrl);

        this.socket.on('connect', () => {
            this.log(`Connected to server as ${isServer ? 'server' : 'client'}`, 'success');
            this.isConnected = true;
            if (this.onServerStatusChanged) {
                this.onServerStatusChanged(isServer);
            }
            // Send the role preference to the server immediately after connecting
            this.socket.emit('role_preference', { isServer: this.isServer });
        });

         this.socket.on('message', (rawMessage) => {
            this.log(`Received: ${rawMessage}`, 'received');
            const parsed = this.parseMessage(rawMessage);
            if (!parsed) {
                this.log('Failed to parse message', 'error');
                return;
            }

            const { code, args } = parsed;
            this.handleIncomingMessage(code, args);
        });

        this.socket.on('disconnect', () => {
            this.log('Disconnected from server', 'warning');
            this.isConnected = false;
            this.role = null;
        });

        this.socket.on('connect_error', (error) => {
            this.log(`Connection Error: ${error.message}`, 'error');
            if (this.onError) this.onError(`Connection Error: ${error.message}`);
        });
    }

    parseMessage(rawMessage) {
        if (typeof rawMessage !== 'string') {
            return null; // Only process strings
        }
        const parts = rawMessage.split('|');
        const code = parseInt(parts[0]);
        if (isNaN(code)) {
            return null; // Invalid code
        }
        const args = parts.slice(1);
        return { code, args };
    }

    sendMessage(code, ...args) {
        if (!this.isConnected) {
            this.log('Attempted to send message while not connected', 'warning');
            return;
        }
        let message = code.toString();
        if (args.length > 0) {
             // Ensure args are uppercase strings, handle null/undefined as NONE if protocol allows
            const formattedArgs = args.map(arg => {
                 if (arg === null || typeof arg === 'undefined') return 'NONE';
                 return String(arg).toUpperCase();
            });
            message += '|' + formattedArgs.join('|');
        }
        
        this.log(`Sending: ${message}`, 'sent');
        this.socket.emit('message', message);
    }

     handleIncomingMessage(code, args) {
        switch (code) {
            case 0:
                 // Initial game state is often sent with code 0 or immediately after connection
                 // In our protocol, P2 sends 0, P1 responds with first move (1|...)
                 // If P1 receives 0, it means P2 is ready. P1 should respond with its first move.
                 // If P2 receives 0, it means P1 is ready (if P1 sends 0 first, protocol seems to imply P2 sends 0) - protocol note contradiction. Assuming P2 sends 0 and P1 replies with 1|...
                 // Let's handle P2 sending 0 as the trigger for P1's first move.
                 if (this.role === 'P1' && this.onGameInitiated) {
                      this.onGameInitiated(); // P1 initiates game after receiving 0 from P2
                 }
                 // If P2 receives 0, it confirms P1 is ready. P2 already initiated by sending 0.
                break;
            case 1:
                // Play a move
                if (args.length >= 2) {
                    const move = args[0];
                    const player = args[1]; // 'B' or 'W'
                    if (this.onMoveReceived) {
                        this.onMoveReceived(move, player);
                    }
                    // Send OK acknowledgment (-1)
                    this.sendOK();
                } else {
                    this.log(`Received malformed move message: ${code}|${args.join('|')}`, 'error');
                    this.sendError(-5); // Message misunderstood
                }
                break;
            case 2:
                // End of game
                if (args.length >= 1) {
                     const winner = args[0]; // 'B', 'W', or 'NONE'
                     if (this.onGameEnd) {
                         this.onGameEnd(winner);
                     }
                     // Send OK acknowledgment (-1) if the other player initiated the end game
                      if (this.role === 'P1' && winner !== 'NONE') this.sendOK(); // Assuming P1 declares win, P2 OKs
                     else if (this.role === 'P2' && winner !== 'NONE') this.sendOK(); // Assuming P2 declares win, P1 OKs
                     else if (winner === 'NONE') this.sendOK(); // Draw is mutually agreed
                 } else {
                     this.log(`Received malformed end game message: ${code}|${args.join('|')}`, 'error');
                     this.sendError(-5); // Message misunderstood
                 }
                break;
            case 3:
                // Resign
                if (this.onGameEnd) {
                     // Determine winner based on who resigned
                     const winner = this.role === 'P1' ? 'W' : 'B'; // If P1 resigns, W wins, and vice versa
                     this.onGameEnd(winner);
                 }
                 // The player receiving the resign message should declare victory (Code 2) and wait for -1
                break;
            case 4:
                // Timeout
                this.log('Received timeout message (Code 4)');
                 // According to protocol, the receiver of 4 should send -1, then the sender of 4 declares winner.
                this.sendOK();
                // Logic to handle timeout and declare winner might be needed in game.js or here.
                break;
            case -1:
                // OK acknowledgment
                this.log('Received OK acknowledgment (Code -1)', 'success');
                 // Logic to handle OK for specific actions (e.g., move acknowledged) could go here.
                break;
            case -2:
                // Internal error
                this.log('Received Internal Error (Code -2)', 'error');
                 if (this.onError) this.onError('Opponent reported internal error');
                // Game should likely be aborted or opponent declares win.
                break;
            case -3:
                // Illegal move
                this.log('Received Illegal Move (Code -3)', 'warning');
                 if (this.onError) this.onError('Your last move was illegal');
                // Game logic needs to handle this (e.g., prompt player to move again)
                break;
            case -5:
                // Message misunderstood/incorrect format
                this.log('Received Message Misunderstood (Code -5)', 'warning');
                 if (this.onError) this.onError('Opponent misunderstood your last message');
                // Game logic needs to handle this (e.g., re-send last message if appropriate)
                break;
            case -6:
                 // Move lost
                 if (args.length >= 2) {
                     const move = args[0];
                     const player = args[1]; // 'B' or 'W'
                     this.log(`Received Move Lost (Code -6) for move ${move} by ${player}`, 'warning');
                     // Game logic needs to handle this (e.g., re-apply the move if it was lost)
                 } else {
                      this.log(`Received malformed Move Lost message: ${code}|${args.join('|')}`, 'error');
                      this.sendError(-5); // Message misunderstood
                 }
                 break;
            case -7:
                // Game aborted
                this.log('Received Game Aborted (Code -7)', 'warning');
                 if (this.onGameEnd) {
                     this.onGameEnd('ABORTED'); // Indicate game was aborted
                 }
                break;
            default:
                this.log(`Received unknown code: ${code}|${args.join('|')}`, 'warning');
                this.sendError(-5); // Message misunderstood;
        }
     }

    // --- Sending methods based on protocol codes ---

     sendInitGame() {
        this.sendMessage(0);
     }

    // Refactored sendMove to use sendMessage
    sendMove(move, player) {
        // move should be like 'C4', player 'B' or 'W'
        this.sendMessage(1, move, player);
    }

    // Refactored endGame to use sendMessage
    sendGameEnd(winner) {
         // winner should be 'B', 'W', or 'NONE'
        this.sendMessage(2, winner);
    }

    sendResign() {
         this.sendMessage(3);
    }

    sendTimeout() {
         this.sendMessage(4);
    }

    sendOK() {
         this.sendMessage(-1);
    }

     sendError(code, ...args) {
         // code should be a negative error code like -2, -3, -5, -6, -7
         this.sendMessage(code, ...args);
     }

    // sendMoveLost is handled by receiving -6

    close() {
        if (this.socket) {
            this.socket.disconnect();
            this.log('NetworkManager closed');
        }
    }

     // Old methods - keep for now if still referenced in game.js, but ideally refactor game.js
    _sendMove(move, player) { this.sendMove(move, player); }
    _endGame(winner) { this.sendGameEnd(winner); }

    disconnect() {
        if (this.socket && this.socket.connected) {
            this.socket.disconnect();
            // Don't set socket to null immediately, let the 'disconnect' event handler do it
            this.log('Attempting to disconnect from server', 'warning');
        } else {
             this.log('Not connected to disconnect', 'info');
        }
    }
} 
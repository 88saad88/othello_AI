class NetworkManager {
    constructor() {
        this.socket = null;
        this.isConnected = false;
        this.role = null;  // 'P1' or 'P2'
        this.isServer = false;
        this.onGameEnd = null;
        this.onError = null;
        this.onRoleAssigned = null;
        this.onGameInitiated = null;
        this.onGameReady = null;
        this.onServerStatusChanged = null;

        // New callbacks for specific message codes
        this.onGameInitiatedByOpponent = null;
        this.onOpponentMoveReceived = null;
        this.onGameEnded = null;
        this.onOpponentResigned = null;
        this.onOpponentClaimedTimeout = null;
        this.onOK = null;
        this.onInternalError = null;
        this.onIllegalMove = null;
        this.onMessageMisunderstood = null;
        this.onMoveLost = null;
        this.onGameAborted = null;

        // Store pending game end info
        this.pendingGameEnd = null;

        // Get communication log element
        this.commsLogElement = document.getElementById('comms-log');
    }

    log(message, type = 'info') {
        if (this.commsLogElement) {
            const logEntry = document.createElement('div');
            logEntry.textContent = `[${new Date().toLocaleTimeString()}] [${type.toUpperCase()}] ${message}`;
            this.commsLogElement.appendChild(logEntry);
            this.commsLogElement.scrollTop = this.commsLogElement.scrollHeight;
        }
        console.log(`[Comms Log] [${type.toUpperCase()}] ${message}`);
    }

    connect(isServer = false) {
        return new Promise((resolve, reject) => {
            if (this.socket && this.socket.connected) {
                this.log('Already connected to server', 'info');
                resolve();
                return;
            }

            this.isServer = isServer;
            
            // Attribution des rôles basée sur isServer
            if (isServer) {
                this.role = 'P1'; // Server = P1 = Black = commence en premier
            } else {
                this.role = 'P2'; // Client = P2 = White = joue en second
            }

            // Récupérer la configuration du serveur
            fetch('/get_server_config')
                .then(response => response.json())
                .then(config => {
                    let serverUrl;
                    
                    if (config.is_server) {
                        // Si on est le serveur, se connecter à localhost
                        serverUrl = `http://localhost:${window.location.port}`;
                        this.log(`[SERVER MODE] Connecting to local game server: ${serverUrl}`, 'info');
                    } else {
                        // Si on est client, se connecter au serveur distant
                        const serverIP = config.server_ip || config.force_server_ip;
                        const serverPort = config.server_port || 4321; // Port du serveur de jeu
                        serverUrl = `http://${serverIP}:${serverPort}`;
                        this.log(`[CLIENT MODE] Connecting to remote game server: ${serverUrl}`, 'info');
                    }
                    
                    this.socket = io(serverUrl);

                    this.socket.on('connect', () => {
                        this.log(`Connected to server as ${isServer ? 'server' : 'client'} with role ${this.role}`, 'success');
                        this.isConnected = true;
                        
                        // Notifier le changement de statut serveur
                        if (this.onServerStatusChanged) {
                            this.onServerStatusChanged(isServer);
                        }
                        
                        // Notifier l'attribution du rôle
                        if (this.onRoleAssigned) {
                            this.onRoleAssigned(this.role);
                        }
                        
                        // Envoyer la préférence de rôle au serveur
                        this.socket.emit('role_preference', { 
                            isServer: this.isServer,
                            role: this.role 
                        });
                        
                        resolve();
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

                    // Ajouter un handler pour l'attribution de rôle par le serveur
                    this.socket.on('role_assigned', (data) => {
                        this.log(`Server assigned role: ${data.role}`, 'info');
                        if (data.role !== this.role) {
                            this.log(`Role mismatch! Expected ${this.role}, got ${data.role}`, 'error');
                            alert(`Role mismatch! Expected ${this.role}, got ${data.role}. Please refresh and reconnect.`);
                        }
                        this.role = data.role;
                        if (this.onRoleAssigned) {
                            this.onRoleAssigned(this.role);
                        }
                    });

                    this.socket.on('disconnect', () => {
                        this.log('Disconnected from server', 'warning');
                        this.isConnected = false;
                        this.role = null;
                    });

                    this.socket.on('connect_error', (error) => {
                        this.log(`Connection Error: ${error.message}`, 'error');
                        if (this.onError) this.onError(`Connection Error: ${error.message}`);
                        reject(error);
                    });
                })
                .catch(error => {
                    this.log(`Failed to get server config: ${error.message}`, 'error');
                    reject(error);
                });
        });
    }

    parseMessage(rawMessage) {
        if (typeof rawMessage !== 'string') {
            return null;
        }
        const parts = rawMessage.split('|');
        const code = parseInt(parts[0]);
        if (isNaN(code)) {
            return null;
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
                this.log('Received Game Initiated (Code 0)', 'info');
                if (this.onGameInitiatedByOpponent) {
                    console.log('CALLING onGameInitiatedByOpponent from NetworkManager');
                    this.onGameInitiatedByOpponent();
                } else {
                    console.log('onGameInitiatedByOpponent is not set!');
                }
                break;
            case 1:
                if (args.length >= 2) {
                    const move = args[0];
                    const playerProtocol = args[1];
                    this.log(`Received Move (Code 1): ${move} by ${playerProtocol}`, 'info');
                    if (this.onOpponentMoveReceived) {
                        console.log('CALLING onOpponentMoveReceived from NetworkManager');
                        if (args.length >= 3) {
                            this.onOpponentMoveReceived(move, playerProtocol, args[2]);
                        } else {
                            this.onOpponentMoveReceived(move, playerProtocol);
                        }
                    } else {
                        console.log('onOpponentMoveReceived is not set!');
                    }
                    this.sendOK();
                } else {
                    this.log(`Received malformed Move message (Code 1) with args: ${args.join('|')}`, 'error');
                    this.sendError(-5);
                }
                break;
            case 2:
                if (args.length >= 1) {
                    const winner = args[0];
                    this.log(`Received Game End (Code 2). Winner: ${winner}`, 'info');
                    
                    // Store the game end info but don't process it yet
                    this.pendingGameEnd = { winner };
                    
                    // Send OK response and wait for final -1 confirmation
                    this.sendOK();
                } else {
                    this.log(`Received malformed Game End message (Code 2) with args: ${args.join('|')}`, 'error');
                    this.sendError(-5);
                }
                break;
            case 3:
                this.log('Received Resign (Code 3)', 'info');
                if (this.onOpponentResigned) {
                    console.log('CALLING onOpponentResigned from NetworkManager');
                    this.onOpponentResigned();
                } else {
                    console.log('onOpponentResigned is not set!');
                }
                this.sendOK();
                break;
            case 4:
                this.log('Received Timeout Claim (Code 4)', 'info');
                if (this.onOpponentClaimedTimeout) {
                    console.log('CALLING onOpponentClaimedTimeout from NetworkManager');
                    this.onOpponentClaimedTimeout();
                } else {
                    console.log('onOpponentClaimedTimeout is not set!');
                }
                this.sendOK();
                break;
            case -1:
                this.log('Received OK acknowledgment (Code -1)', 'success');
                
                // Check if this is the final confirmation for a pending game end
                if (this.pendingGameEnd) {
                    console.log('Processing pending game end after receiving final -1');
                    if (this.onGameEnded) {
                        console.log('CALLING onGameEnded from NetworkManager');
                        this.onGameEnded(this.pendingGameEnd.winner);
                    }
                    this.pendingGameEnd = null;
                } else if (this.onOK) {
                    console.log('CALLING onOK from NetworkManager');
                    this.onOK();
                } else {
                    console.log('onOK is not set!');
                }
                break;
            case -2:
                this.log('Received Internal Error (Code -2)', 'error');
                if (this.onInternalError) {
                    console.log('CALLING onInternalError from NetworkManager');
                    this.onInternalError();
                } else if (this.onError) {
                    this.onError('Opponent reported internal error');
                } else {
                    console.log('onInternalError is not set!');
                }
                break;
            case -3:
                this.log('Received Illegal Move (Code -3)', 'warning');
                if (this.onIllegalMove) {
                    console.log('CALLING onIllegalMove from NetworkManager');
                    this.onIllegalMove();
                } else if (this.onError) {
                    this.onError('Your last move was illegal');
                } else {
                    console.log('onIllegalMove is not set!');
                }
                break;
            case -5:
                this.log('Received Message Misunderstood (Code -5)', 'warning');
                if (this.onMessageMisunderstood) {
                    console.log('CALLING onMessageMisunderstood from NetworkManager');
                    this.onMessageMisunderstood();
                } else if (this.onError) {
                    this.onError('Opponent misunderstood your last message');
                } else {
                    console.log('onMessageMisunderstood is not set!');
                }
                break;
            case -6:
                if (args.length >= 2) {
                    const move = args[0];
                    const player = args[1];
                    this.log(`Received Move Lost (Code -6) for move ${move} by ${player}`, 'warning');
                    if (this.onMoveLost) {
                        console.log('CALLING onMoveLost from NetworkManager');
                        this.onMoveLost(move, player);
                    } else {
                        console.log('onMoveLost is not set!');
                    }
                } else {
                    this.log(`Received malformed Move Lost message (Code -6) with args: ${args.join('|')}`, 'error');
                    this.sendError(-5);
                }
                break;
            case -7:
                this.log('Received Game Aborted (Code -7)', 'warning');
                if (this.onGameAborted) {
                    console.log('CALLING onGameAborted from NetworkManager');
                    this.onGameAborted();
                } else if (this.onGameEnd) {
                    this.onGameEnd('ABORTED');
                } else {
                    console.log('onGameAborted is not set!');
                }
                break;
            default:
                this.log(`Received unknown code: ${code}|${args.join('|')}`, 'warning');
                this.sendError(-5);
        }
    }

    // Getter pour savoir si c'est le tour du joueur
    isMyTurn(currentPlayer) {
        // P1 = Black = 'B', P2 = White = 'W'
        const myColor = this.role === 'P1' ? 'B' : 'W';
        return currentPlayer === myColor;
    }

    // Getter pour obtenir la couleur du joueur
    getMyColor() {
        return this.role === 'P1' ? 'B' : 'W';
    }

    sendInitGame() {
        this.sendMessage(0);
    }

    sendMove(move, player) {
        this.sendMessage(1, move, player);
    }

    sendGameEnd(winner) {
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
        this.sendMessage(code, ...args);
    }

    close() {
        if (this.socket) {
            this.socket.disconnect();
            this.log('NetworkManager closed');
        }
    }

    disconnect() {
        if (this.socket && this.socket.connected) {
            this.socket.disconnect();
            this.log('Attempting to disconnect from server', 'warning');
        } else {
            this.log('Not connected to disconnect', 'info');
        }
    }
}
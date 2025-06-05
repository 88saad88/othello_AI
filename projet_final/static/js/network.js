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

        this.messageHandlers = new Map();
        this.logElement = document.getElementById('network-log');
        
        // WebSocket connection to Flask-SocketIO server
        this.wsSocket = null;
        this.tcpHost = 'localhost';
        this.tcpPort = 4321;
    }

    log(message, type = 'info') {
        const timestamp = new Date().toLocaleTimeString();
        const logMessage = `[${timestamp}] ${message}`;
        console.log(`[NetworkManager] ${logMessage}`);
        
        if (this.commsLogElement) {
            const logEntry = document.createElement('div');
            logEntry.className = `log-entry ${type}`;
            logEntry.innerHTML = `<span class="timestamp">${timestamp}</span> ${message}`;
            this.commsLogElement.appendChild(logEntry);
            this.commsLogElement.scrollTop = this.commsLogElement.scrollHeight;
        }
    }

    connect(isServer = false) {
        return new Promise((resolve, reject) => {
            this.isServer = isServer;
            this.log(`[${isServer ? 'SERVER' : 'CLIENT'} MODE] Connecting to server...`, 'info');
            
            // Connect to Flask-SocketIO server
            this.wsSocket = io();
            
            this.wsSocket.on('connect', () => {
                this.log('WebSocket connected to Flask server', 'success');
                
                if (isServer) {
                    // Server mode: start TCP server first
                    this.startTcpServer().then(() => {
                        // Then connect to our own TCP server via bridge
                        this.connectToTcpServer('localhost', this.tcpPort).then(() => {
                            resolve();
                        }).catch(reject);
                    }).catch(reject);
                } else {
                    // Client mode: connect to remote TCP server
                    const serverIP = sessionStorage.getItem('serverIP') || 'localhost';
                    const serverPort = parseInt(sessionStorage.getItem('serverPort')) || 4321;
                    
                    this.connectToTcpServer(serverIP, serverPort).then(() => {
                        resolve();
                    }).catch(reject);
                }
            });
            
            this.wsSocket.on('disconnect', () => {
                this.log('WebSocket disconnected', 'warning');
                this.isConnected = false;
            });
            
            this.wsSocket.on('tcp_connected', (data) => {
                this.log(`Connected to TCP server ${data.host}:${data.port}`, 'success');
                this.isConnected = true;
                
                // Attendre d'abord l'assignation de rôle avant d'envoyer le code 0
                console.log('[NetworkManager] TCP connected - waiting for role assignment before sending init');
            });
            
            this.wsSocket.on('tcp_connection_failed', (data) => {
                this.log(`TCP connection failed: ${data.error}`, 'error');
                reject(new Error(data.error));
            });
            
            this.wsSocket.on('tcp_message', (message) => {
                this.log(`Received: ${JSON.stringify(message)}`, 'info');
                this.handleTcpMessage(message);
            });
            
            this.wsSocket.on('tcp_error', (data) => {
                this.log(`TCP error: ${data.error}`, 'error');
            });
            
            this.wsSocket.on('tcp_disconnected', () => {
                this.log('TCP connection closed', 'warning');
                this.isConnected = false;
            });
            
            // Timeout protection
            setTimeout(() => {
                if (!this.isConnected) {
                    reject(new Error('Connection timeout'));
                }
            }, 10000);
        });
    }

    startTcpServer() {
        return new Promise((resolve, reject) => {
            this.log('Starting TCP server...', 'info');
            
            fetch('/api/network/start-server', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    port: this.tcpPort
                })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    this.log(`TCP server started: ${data.message}`, 'success');
                    
                    // Update server info display
                    const serverIPElement = document.getElementById('server-ip');
                    const serverPortElement = document.getElementById('server-port');
                    const fullAddressElement = document.getElementById('full-address');
                    
                    if (serverIPElement) serverIPElement.textContent = data.ip;
                    if (serverPortElement) serverPortElement.textContent = data.port;
                    if (fullAddressElement) fullAddressElement.textContent = `${data.ip}:${data.port}`;
                    
                    resolve();
                } else {
                    reject(new Error(data.error));
                }
            })
            .catch(reject);
        });
    }

    connectToTcpServer(host, port) {
        return new Promise((resolve, reject) => {
            this.tcpHost = host;
            this.tcpPort = port;
            
            this.log(`Connecting to TCP server ${host}:${port}...`, 'info');
            
            this.wsSocket.emit('tcp_connect', {
                host: host,
                port: port
            });
            
            // Wait for connection confirmation
            const connectionTimeout = setTimeout(() => {
                reject(new Error('TCP connection timeout'));
            }, 5000);
            
            this.wsSocket.once('tcp_connected', () => {
                clearTimeout(connectionTimeout);
                resolve();
            });
            
            this.wsSocket.once('tcp_connection_failed', (data) => {
                clearTimeout(connectionTimeout);
                reject(new Error(data.error));
            });
        });
    }

    handleTcpMessage(message) {
        const msgType = message.type;
        console.log('[NetworkManager] Handling TCP message:', msgType, message);
        
        switch(msgType) {
            case 'role_assigned':
                this.role = message.role;
                this.log(`Role assigned: ${this.role}`, 'success');
                
                // Seul P2 (White) envoie le code 0 d'initialisation selon le protocole
                if (this.role === 'P2') {
                    console.log('[NetworkManager] P2 (White) assigned - automatically sending init game message (code 0)');
                    setTimeout(() => {
                        this.sendInitGame();
                        this.log('P2 auto-sent initialization message', 'info');
                    }, 200); // Petit délai pour s'assurer que la connexion est stable
                } else {
                    console.log('[NetworkManager] P1 (Black) assigned - waiting for P2 to initialize game, then will play first move');
                }
                
                // For P1, we need to trigger game start when P2 initializes
                // This happens by monitoring for the first move received
                
                if (this.messageHandlers.has(-1)) {
                    this.messageHandlers.get(-1)(this.role);
                }
                break;
                
            case 'ok':
                this.log(`Server OK received - Game is ready to start!`, 'success');
                
                // TRIGGER game_ready event for the game logic when we receive OK
                // This happens when P2 sends code 0 and server broadcasts -1 to all
                if (this.onGameReady) {
                    this.onGameReady({
                        message: 'Game initialized successfully',
                        role: this.role
                    });
                }
                break;
                
            case 'play_first_trigger':
                this.log(`Received first move trigger - P1 should play now!`, 'success');
                
                // Directly call the game logic to trigger first move
                // Use a special code -99 for first move trigger
                if (this.messageHandlers.has(-99)) {
                    this.messageHandlers.get(-99)();
                }
                
                // Also call onGameReady for compatibility
                if (this.onGameReady) {
                    this.onGameReady({
                        message: 'Game started - P1 plays first',
                        role: this.role
                    });
                }
                break;
                
            case 'opponent_move':
                this.log(`Opponent move: ${message.move} by ${message.player}`, 'info');
                
                // Just notify the game logic about the move event
                if (this.messageHandlers.has(1)) {
                    this.messageHandlers.get(1)(message.move, message.player);
                }
                break;
                
            case 'opponent_resigned':
                this.log('Opponent resigned', 'warning');
                if (this.messageHandlers.has(3)) {
                    this.messageHandlers.get(3)();
                }
                break;
                
            case 'timeout_claimed':
                this.log('Timeout claimed', 'warning');
                if (this.messageHandlers.has(4)) {
                    this.messageHandlers.get(4)();
                }
                break;
                
            case 'illegal_move':
                this.log(`Illegal move: ${message.message}`, 'error');
                break;
                
            case 'game_over':
                this.log(`Game over: Winner ${message.winner}`, 'warning');
                if (this.messageHandlers.has(2)) {
                    this.messageHandlers.get(2)(message.winner);
                }
                break;
                
            default:
                this.log(`Unknown message type: ${msgType}`, 'warning');
        }
    }

    on(code, handler) {
        this.messageHandlers.set(code, handler);
    }

    send(message) {
        if (!this.isConnected || !this.wsSocket) {
            this.log('Cannot send message: not connected', 'error');
            return;
        }

        this.log(`Sending: ${JSON.stringify(message)}`, 'info');
        this.wsSocket.emit('tcp_send', { message: message });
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
        console.log('[NetworkManager] Sending init game message (code 0)');
        this.log('Sending game initialization request...', 'info');
        this.send({ type: 'init_game' });
    }

    sendMove(move, player) {
        this.send({ 
            type: 'move', 
            move: move, 
            player: player 
        });
    }

    sendGameEnd(winner) {
        this.send({ 
            type: 'game_end', 
            winner: winner 
        });
    }

    sendResign() {
        this.send({ type: 'resign' });
    }

    sendTimeout() {
        this.send({ type: 'timeout' });
    }

    sendOK() {
        this.send({ type: 'ok' });
    }

    sendError(code, ...args) {
        this.send({ 
            type: 'error', 
            code: code, 
            args: args 
        });
    }

    close() {
        this.isConnected = false;
        if (this.wsSocket) {
            this.wsSocket.disconnect();
        }
        this.log('NetworkManager closed');
    }

    disconnect() {
        this.isConnected = false;
        if (this.wsSocket) {
            this.wsSocket.disconnect();
        }
        this.log('Disconnected from server', 'info');
    }
}
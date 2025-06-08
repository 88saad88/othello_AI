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

        this.lastSentMessage = null; // Protection contre les messages dupliqués
        this.lastMessageTime = 0;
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
                        // Server connects to its own TCP server via localhost (not external IP)
                        this.connectToTcpServer('localhost', this.tcpPort).then(() => {
                            resolve();
                        }).catch(reject);
                    }).catch(reject);
                } else {
                    // Client mode: connect to remote TCP server using external IP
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
            
            const maxRetries = 3;
            let retryCount = 0;
            
            const tryConnect = () => {
                this.log(`Connecting to TCP server ${host}:${port} (attempt ${retryCount + 1}/${maxRetries})...`, 'info');
                
                this.wsSocket.emit('tcp_connect', {
                    host: host,
                    port: port
                });
                
                // Wait for connection confirmation
                const connectionTimeout = setTimeout(() => {
                    if (retryCount < maxRetries - 1) {
                        retryCount++;
                        this.log(`Connection attempt ${retryCount} failed, retrying...`, 'warning');
                        tryConnect();
                    } else {
                        reject(new Error(`TCP connection failed after ${maxRetries} attempts`));
                    }
                }, 5000);
                
                this.wsSocket.once('tcp_connected', () => {
                    clearTimeout(connectionTimeout);
                    this.log(`Successfully connected to ${host}:${port}`, 'success');
                    resolve();
                });
                
                this.wsSocket.once('tcp_connection_failed', (data) => {
                    clearTimeout(connectionTimeout);
                    if (retryCount < maxRetries - 1) {
                        retryCount++;
                        this.log(`Connection failed (${data.error}), retrying...`, 'warning');
                        setTimeout(tryConnect, 1000); // Wait 1 second before retry
                    } else {
                        reject(new Error(`Failed to connect after ${maxRetries} attempts: ${data.error}`));
                    }
                });
            };
            
            tryConnect();
        });
    }

    handleTcpMessage(message) {
        // Parse raw TCP message
        const rawMessage = message.raw_message?.trim();
        if (!rawMessage) {
            console.error('Received empty message');
            return;
        }

        // Handle special internal messages first
        if (rawMessage === "PLAY_FIRST") {
            console.log('[NetworkManager] Received PLAY_FIRST trigger');
            // Trigger P1 to play the first move via a special code
            if (this.messageHandlers.has(-99)) {
                this.messageHandlers.get(-99)();
            }
            return;
        }

        const parts = rawMessage.split('|');
        const code = parseInt(parts[0]);

        switch(code) {
            case -1: // OK or Role Assignment
                if (parts.length > 1) {
                    // Role assignment
                    const role = parts[1]; // P1 or P2
                    console.log(`[NetworkManager] Received role assignment: ${role}`);
                    if (this.messageHandlers.has(-1)) {
                        this.messageHandlers.get(-1)(role);
                    }
                } else {
                    // Simple OK
                    if (this.messageHandlers.has(-1)) {
                        this.messageHandlers.get(-1)();
                    }
                }
                break;

            case 1: // Move
                if (parts.length !== 3) {
                    console.error('Invalid move message format');
                    return;
                }
                const [_, move, player] = parts;
                if (this.messageHandlers.has(1)) {
                    this.messageHandlers.get(1)(move, player);
                }
                break;

            case 2: // Game End
                if (parts.length !== 2) {
                    console.error('Invalid game end message format');
                    return;
                }
                const winner = parts[1];
                if (this.messageHandlers.has(2)) {
                    this.messageHandlers.get(2)(winner);
                }
                break;

            case 3: // Resign
                if (this.messageHandlers.has(3)) {
                    this.messageHandlers.get(3)();
                }
                break;

            case 4: // Timeout
                if (this.messageHandlers.has(4)) {
                    this.messageHandlers.get(4)();
                }
                break;

            case -2: // Internal Error
                if (this.messageHandlers.has(-2)) {
                    this.messageHandlers.get(-2)();
                }
                break;

            case -3: // Illegal Move
                if (this.messageHandlers.has(-3)) {
                    this.messageHandlers.get(-3)();
                }
                break;

            case -5: // Message Misunderstood
                if (this.messageHandlers.has(-5)) {
                    this.messageHandlers.get(-5)();
                }
                break;

            case -6: // Move Lost
                if (parts.length !== 3) {
                    console.error('Invalid move lost message format');
                    return;
                }
                if (this.messageHandlers.has(-6)) {
                    this.messageHandlers.get(-6)(parts[1], parts[2]);
                }
                break;

            case -7: // Game Aborted
                if (this.messageHandlers.has(-7)) {
                    this.messageHandlers.get(-7)();
                }
                break;

            default:
                console.error(`Unknown message code: ${code}`);
                break;
        }
    }

    on(code, handler) {
        this.messageHandlers.set(code, handler);
    }

    send(message) {
        console.log('[NetworkManager] send() called with message:', message);
        
        if (!this.isConnected || !this.wsSocket) {
            console.error('[NetworkManager] Cannot send message: not connected. State:', {
                isConnected: this.isConnected,
                wsSocket: !!this.wsSocket
            });
            this.log('Cannot send message: not connected', 'error');
            return;
        }

        // Convert JSON message to protocol format
        let protocolMessage = '';
        switch(message.type) {
            case 'init_game':
                protocolMessage = '0';
                console.log('🔥 [NetworkManager] Converting init_game to protocol message: 0');
                break;
            case 'move':
                protocolMessage = `1|${message.move}|${message.player}`;
                break;
            case 'game_end':
                protocolMessage = `2|${message.winner}`;
                break;
            case 'resign':
                protocolMessage = '3';
                break;
            case 'timeout':
                protocolMessage = '4';
                break;
            default:
                this.log(`Unknown message type: ${message.type}`, 'error');
                return;
        }

        console.log('🔥 [NetworkManager] About to emit tcp_send with:', protocolMessage);
        this.log(`🔥 Sending protocol message: ${protocolMessage}`, 'info');
        this.wsSocket.emit('tcp_send', { raw_message: protocolMessage + '\n' });
        console.log('🔥 [NetworkManager] tcp_send emitted successfully');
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
        console.log('🔥 [NetworkManager] sendInitGame called');
        console.log('🔥 [NetworkManager] Current state:', {
            isConnected: this.isConnected,
            wsSocket: !!this.wsSocket,
            role: this.role
        });
        
        this.log('🔥 Sending game initialization request...', 'info');
        this.send({ type: 'init_game' });
        console.log('🔥 [NetworkManager] sendInitGame completed');
    }

    sendMove(move, player) {
        // Protection contre les messages dupliqués
        const currentMessage = `1|${move}|${player}`;
        const currentTime = Date.now();
        
        console.log(`[NetworkManager] [SENDMOVE CALLED] move: ${move}, player: ${player}`);
        console.log(`[NetworkManager] [SENDMOVE STACK]`, new Error().stack);
        
        if (this.lastSentMessage === currentMessage && (currentTime - this.lastMessageTime) < 1000) {
            console.log('[NetworkManager] [ANTI-DUPLICATE] Ignoring duplicate move message:', currentMessage);
            return;
        }
        
        this.lastSentMessage = currentMessage;
        this.lastMessageTime = currentTime;
        
        console.log('[NetworkManager] Sending move message:', currentMessage);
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
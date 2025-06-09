import asyncio
import json
import socket
import threading
import time
import uuid
import random
from flask import Flask, render_template, request, jsonify, session
from flask_socketio import SocketIO, emit
from src.othello_engine import GameManager, Player, OthelloBoard, EasyAI, MediumAI, HardAI

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

socketio = SocketIO(app, cors_allowed_origins="*")

# Global game instances for different clients
game_instances = {}
server_socket = None
client_connections = []
websocket_to_tcp_bridge = {}  # Map WebSocket session ID to TCP client socket

# Add turn management for network game
network_game_state = {
    'current_turn': 'B',  # B for Black (P1), W for White (P2)
    'game_active': False,
    'players': {},  # Will store socket -> role mapping (e.g., {socket: 'P1'})
    'last_moves': {},  # Maps role to last validated move for recovery
    'move_history': []  # List of all valid moves for recovery
}

# Global state for the TCP server
tcp_server_socket = None
tcp_server_thread = None

# A shared game instance for network play
network_game_manager = GameManager()

def get_game_instance():
    """Get or create a game instance for the current session"""
    session_id = session.get('session_id', 'default')
    if session_id not in game_instances:
        game_instances[session_id] = GameManager()
    return game_instances[session_id]

@app.before_request
def before_request():
    """Ensure each session has an ID"""
    if 'session_id' not in session:
        session['session_id'] = str(uuid.uuid4())

# Routes pour la navigation
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/solo')
def solo_options():
    return render_template('solo_options.html')

@app.route('/online')
def online_options():
    return render_template('online_options.html')

@app.route('/solo/game')
def solo_game():
    return render_template('solo_game.html')

@app.route('/online/game')
def online_game():
    return render_template('online_game.html')

# API Routes pour le jeu
@app.route('/api/game/state')
def get_game_state():
    """Get current game state"""
    game = get_game_instance()
    return jsonify(game.get_game_state())

@app.route('/api/game/reset', methods=['POST'])
def reset_game():
    """Reset the game"""
    game = get_game_instance()
    game.reset_game()
    return jsonify({'success': True, 'state': game.get_game_state()})

@app.route('/api/game/move', methods=['POST'])
def make_move():
    """Make a move on the board"""
    data = request.get_json()
    notation = data.get('move')  # Format: "A1", "B2", etc.
    player = data.get('player')  # "B" for black, "W" for white
    
    game = get_game_instance()
    result = game.make_move(notation, player)
    
    return jsonify(result)

@app.route('/api/game/ai-move', methods=['POST'])
def get_ai_move():
    """Get AI move suggestion"""
    data = request.get_json()
    difficulty = data.get('difficulty', 'medium')  # easy, medium, hard
    
    game = get_game_instance()
    ai_move = game.get_ai_move(difficulty)
    
    if ai_move:
        # Also make the move automatically
        result = game.make_move(ai_move)
        return jsonify({
            'success': True,
            'move': ai_move,
            'game_state': result['game_state']
        })
    else:
        return jsonify({
            'success': False,
            'message': 'No valid AI move available'
        })

@app.route('/api/game/ai-suggestion', methods=['POST'])
def get_ai_suggestion():
    """Get AI move suggestion WITHOUT applying it to the board"""
    data = request.get_json()
    difficulty = data.get('difficulty', 'hard')  # easy, medium, hard
    board_state = data.get('board_state')  # Board state from client
    current_player = data.get('current_player', 'black')  # Who should play
    game_mode = data.get('game_mode') # 'network' or solo
    
    game_for_ai = None

    if game_mode == 'network':
        # For network games, use the provided board state if available, otherwise fall back to server instance
        if board_state:
            # Use the provided board state from the client (most up-to-date)
            temp_game = GameManager()
            temp_game.board = OthelloBoard()
            
            # Convert board state
            for r in range(8):
                for c in range(8):
                    if board_state[r][c] == 'black':
                        temp_game.board.board[r][c] = Player.BLACK
                    elif board_state[r][c] == 'white':
                        temp_game.board.board[r][c] = Player.WHITE
                    else:
                        temp_game.board.board[r][c] = None
            
            # Set current player
            temp_game.board.current_player = Player.BLACK if current_player == 'black' else Player.WHITE
            game_for_ai = temp_game
            print(f"🔄 Using provided board state from client for network AI")
        else:
            # Fall back to server's game instance
            game_for_ai = game_instances.get('network_game')
            if not game_for_ai:
                # If no network game exists, create one
                game_for_ai = GameManager()
                game_instances['network_game'] = game_for_ai
            
            # Ensure the current player in the game manager is correctly set for the AI call
            game_for_ai.board.current_player = Player.BLACK if current_player == 'black' else Player.WHITE
            print(f"🔄 Using server's game instance for network AI")
    elif board_state:
        # For solo games with a provided board state (e.g., analysis tools)
        temp_game = GameManager()
        temp_game.board = OthelloBoard()
        
        # Convert board state
        for r in range(8):
            for c in range(8):
                if board_state[r][c] == 'black':
                    temp_game.board.board[r][c] = Player.BLACK
                elif board_state[r][c] == 'white':
                    temp_game.board.board[r][c] = Player.WHITE
                else:
                    temp_game.board.board[r][c] = None
        
        # Set current player
        temp_game.board.current_player = Player.BLACK if current_player == 'black' else Player.WHITE
        
        game_for_ai = temp_game
    else:
        # Fallback for solo games without a provided board state
        game_for_ai = get_game_instance()

    if not game_for_ai:
        return jsonify({'success': False, 'message': 'Could not determine game instance for AI suggestion.'})
    
    # Get AI suggestion without modifying the board
    if difficulty == 'easy':
        ai_player = EasyAI()
    elif difficulty == 'medium':
        ai_player = MediumAI()
    elif difficulty == 'hard':
        ai_player = HardAI()
    else:
        return jsonify({'success': False, 'message': 'Invalid difficulty'})
    
    player_enum = Player.BLACK if current_player == 'black' else Player.WHITE
    
    print(f"🚀 IA C calculation - Player requested: {current_player}")
    print(f"🔍 Board state for AI - Empty cells: {sum(row.count(None) for row in game_for_ai.board.board)}")
    
    # Debug: Show current board state
    board_debug = []
    for r in range(8):
        row_debug = []
        for c in range(8):
            cell = game_for_ai.board.board[r][c]
            if cell == Player.BLACK:
                row_debug.append('B')
            elif cell == Player.WHITE:
                row_debug.append('W')
            else:
                row_debug.append('.')
        board_debug.append(''.join(row_debug))
    print(f"🔍 Current board state:")
    for i, row in enumerate(board_debug):
        print(f"  Row {i+1}: {row}")
    
    move = ai_player.get_move(game_for_ai.board, player_enum)
    
    if move:
        print(f"✅ IA C suggests: {move.to_notation()} for {current_player}")
        return jsonify({
            'success': True,
            'move': move.to_notation(),
            'move_coords': {'row': move.row, 'col': move.col}
        })
    else:
        print(f"❌ IA C found no valid moves for {current_player}")
        return jsonify({
            'success': False,
            'message': 'No valid AI move available'
        })

@app.route('/api/game/mode', methods=['POST'])
def set_game_mode():
    """Set game mode"""
    data = request.get_json()
    mode = data.get('mode')  # pvp, ai-easy, ai-medium, ai-hard
    
    game = get_game_instance()
    game.set_game_mode(mode)
    
    return jsonify({'success': True, 'mode': mode})

@app.route('/api/game/valid-moves')
def get_valid_moves():
    """Get valid moves for current player"""
    game = get_game_instance()
    valid_moves = [move.to_notation() for move in game.board.get_valid_moves()]
    return jsonify({'valid_moves': valid_moves})

@app.route('/api/game/hint', methods=['POST'])
def get_hint():
    """Get AI hint for best move"""
    data = request.get_json()
    difficulty = data.get('difficulty', 'hard')  # Use hard AI for hints
    
    game = get_game_instance()
    hint_move = game.get_ai_move(difficulty)
    
    return jsonify({
        'success': bool(hint_move),
        'hint': hint_move
    })

@socketio.on('connect')
def on_websocket_connect():
    """Handle WebSocket client connection"""
    print(f'WebSocket client {request.sid} connected')
    emit('connection_status', {'status': 'connected'})

@socketio.on('disconnect')
def on_websocket_disconnect():
    """Handle WebSocket client disconnection"""
    print(f'WebSocket client {request.sid} disconnected')
    
    # Close TCP connection if exists
    if request.sid in websocket_to_tcp_bridge:
        tcp_socket = websocket_to_tcp_bridge[request.sid]
        try:
            tcp_socket.close()
        except:
            pass
        del websocket_to_tcp_bridge[request.sid]

@socketio.on('tcp_connect')
def on_tcp_connect(data):
    """Connects a WebSocket client to a raw TCP server."""
    sid = request.sid
    try:
        host = data.get('host', 'localhost')
        port = int(data.get('port', 4321))
        
        tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        tcp_socket.connect((host, port))
        
        websocket_to_tcp_bridge[sid] = tcp_socket
        
        def tcp_receiver(ws_sid):
            """Receives messages from TCP and forwards them to the WebSocket client."""
            tcp_sock = websocket_to_tcp_bridge.get(ws_sid)
            if not tcp_sock: return

            buffer = ""
            try:
                while True:
                    raw_data = tcp_sock.recv(1024)
                    if not raw_data: break
                    
                    buffer += raw_data.decode('utf-8')
                    while '\n' in buffer:
                        message, buffer = buffer.split('\n', 1)
                        if message.strip():
                            print(f"TCP -> Bridge -> Client: {message.strip()}")
                            socketio.emit('tcp_message', {'raw_message': message.strip()}, room=ws_sid)
            except Exception as e:
                print(f"TCP receiver error for {ws_sid}: {e}")
            finally:
                if ws_sid in websocket_to_tcp_bridge: 
                    del websocket_to_tcp_bridge[ws_sid]
                socketio.emit('tcp_disconnected', room=ws_sid)
        
        thread = threading.Thread(target=tcp_receiver, args=(sid,))
        thread.daemon = True
        thread.start()
        
        emit('tcp_connected', {'host': host, 'port': port})
        
    except Exception as e:
        print(f"TCP connection failed for {sid}: {e}")
        emit('tcp_connection_failed', {'error': str(e)})

@socketio.on('tcp_send')
def on_tcp_send(data):
    """Forwards a message from a WebSocket client to the TCP server."""
    sid = request.sid
    if sid not in websocket_to_tcp_bridge:
        return emit('tcp_error', {'error': 'Not connected to TCP server'})
    
    try:
        tcp_socket = websocket_to_tcp_bridge[sid]
        raw_message = data.get('raw_message')
        
        if raw_message:
            print(f"Client -> Bridge -> TCP: {raw_message.strip()}")
            if not raw_message.endswith('\n'):
                raw_message += '\n'
            tcp_socket.sendall(raw_message.encode('utf-8'))
        else:
            emit('tcp_error', {'error': 'No raw_message provided'})

    except Exception as e:
        print(f"TCP send error for {sid}: {e}")
        emit('tcp_error', {'error': str(e)})

def convert_pipe_to_json(pipe_message):
    """Convert pipe-separated TCP message to JSON format for WebSocket clients
    This function should be protocol-agnostic and work with any TCP Othello server"""
    
    # Handle special internal triggers (bridge-specific)
    if pipe_message == "PLAY_FIRST":
        print("Converting PLAY_FIRST trigger:", pipe_message)
        return {"type": "play_first_trigger"}
    
    # Parse standard pipe format
    parts = pipe_message.split('|')
    if not parts:
        return None
    
    try:
        code = int(parts[0])
    except ValueError:
        return None
    
    if code == -1:  # OK / Acknowledgment
        return {"type": "ok", "message": "OK"}
    
    elif code == 1:  # Move
        if len(parts) >= 3:
            move = parts[1]
            player = parts[2]
            if move == "NONE":
                return {
                    "type": "opponent_pass",
                    "move": "NONE",
                    "player": player,
                    "message": f"Player {player} passed their turn"
                }
            else:
                return {
                    "type": "opponent_move",
                    "move": move,
                    "player": player
                }
    
    elif code == 2:  # Game Over
        if len(parts) >= 2:
            winner = parts[1]
            return {"type": "game_over", "winner": winner}
    
    elif code == 3:  # Resign
        return {"type": "opponent_resigned"}
    
    elif code == 4:  # Timeout
        return {"type": "timeout_claimed"}
    
    elif code == -2:  # Internal Error
        return {"type": "internal_error", "message": "Server internal error"}
    
    elif code == -3:  # Illegal Move
        return {"type": "illegal_move", "message": "Illegal move"}
    
    elif code == -5:  # Message Misunderstood
        return {"type": "message_misunderstood", "message": "Message not understood"}
    
    elif code == -6:  # Move Lost
        if len(parts) >= 3:
            return {"type": "move_lost", "move": parts[1], "player": parts[2]}
    
    elif code == -7:  # Game Aborted
        return {"type": "game_aborted", "message": "Game aborted"}
    
    # Unknown code
    return {"type": "unknown", "code": code, "message": pipe_message}

def convert_json_to_pipe(json_message):
    """Convert JSON message to pipe format"""
    msg_type = json_message.get('type')
    
    if msg_type == 'init_game':
        return "0"
    elif msg_type == 'move':
        move = json_message.get('move', '').upper()
        player = json_message.get('player', '').upper()
        return f"1|{move}|{player}"
    elif msg_type == 'resign':
        return "3"
    elif msg_type == 'timeout':
        return "4"
    elif msg_type == 'end_game':
        winner = json_message.get('winner', '').upper()
        return f"2|{winner}"
    
    return "0"  # Default to init game

# Network game functions (TCP server for direct connections)
def handle_client_connection(client_socket, addr):
    """Handles a single TCP client's connection and all its messages."""
    global network_game_state
    
    print(f"🔗 Client TCP connecté: {addr}")
    
    # Add client to connections list
    client_connections.append(client_socket)
    
    # Assign role based on IP address to fix WebSocket bridge role conflict
    # Bridge connections (127.0.0.1) should get P1 (representing the server)
    # Direct connections (external IPs) should get P2 (representing the client)
    if addr[0] == '127.0.0.1':
        role = "P1"  # Bridge connection represents the server (Black)
    else:
        role = "P2"  # Direct connection is the actual client (White)
    
    # Store the mapping between socket and role
    network_game_state['players'][client_socket] = role
    
    print(f"👤 Rôle assigné au client {addr}: {role}")
    
    # NOTE: Do not send role assignment automatically
    # The client will discover their role through game flow
    
    # Auto-initialize game when players are connected (WebSocket or direct TCP)
    if len(client_connections) >= 1:  # Allow WebSocket bridge connection
        print(f"🎮 {len(client_connections)} connexion(s) - Prêt pour l'initialisation du jeu")
        
        # Don't auto-initialize here - wait for explicit initialization message
        # This allows both WebSocket and direct TCP modes to work properly
        print("⏳ En attente du message d'initialisation explicite")
    
    buffer = ""
    consecutive_errors = 0  # Track consecutive errors to prevent loops
    
    # Gestion d'erreurs améliorée selon nouveau protocole
    error_counts = {
        'malformed': 0,
        'timeout': 0,
        'illegal_move': 0,
        'server_error': 0
    }
    last_sent_message = None  # Pour récupération coup perdu
    
    try:
        while True:
            # Timeout protocole: 60 secondes (1 minute)
            client_socket.settimeout(60.0)
            data = client_socket.recv(1024)
            if not data:
                print(f"🔌 Client {addr} ({role}) déconnecté (no data)")
                break
            
            # Reset consecutive errors on successful receive
            consecutive_errors = 0
            
            # Decode and add to buffer
            try:
                buffer += data.decode('utf-8')
            except UnicodeDecodeError as e:
                print(f"⚠️ Erreur de décodage UTF-8 de {addr} ({role}): {e}")
                consecutive_errors += 1
                if consecutive_errors > 3:
                    print(f"❌ Trop d'erreurs consécutives pour {addr} ({role})")
                    break
                continue
            
            # Process complete messages (ending with \n)
            while '\n' in buffer:
                message, buffer = buffer.split('\n', 1)
                message = message.strip()
                
                if not message:
                    continue
                
                print(f"📨 Message reçu de {addr} ({role}): {message}")
                
                # Process message using protocol logic
                response = process_protocol_message(message, role)
                
                # Mémoriser le dernier message pour récupération
                if message.startswith("1|"):
                    last_sent_message = message
                
                if response is not None:
                    # Gérer les codes d'erreur avec comptage
                    if response in ["-3", "-5", "-2"]:
                        error_type = {"-3": "illegal_move", "-5": "malformed", "-2": "server_error"}[response]
                        error_counts[error_type] += 1
                        print(f"⚠️ Erreur {error_type} #{error_counts[error_type]} pour {addr} ({role})")
                        
                        if error_counts[error_type] >= 2:
                            # 2 erreurs du même type = abandon
                            print(f"💥 2 erreurs {error_type} - abandon automatique pour {addr} ({role})")
                            send_tcp_message(client_socket, "-7")  # Code abandon
                            break
                        else:
                            # Première erreur - envoyer code d'erreur normal
                            print(f"📤 Première erreur {error_type} à {addr} ({role}): {response}")
                            send_tcp_message(client_socket, response)
                    elif response.startswith("1|") and "|GAME_END|" in response:
                        # Special case: move + game end
                        parts = response.split("|GAME_END|")
                        move_part = parts[0]  # "1|move|player"
                        winner_code = parts[1]  # "winner"
                        
                        # First broadcast the move
                        sender_socket = get_socket_for_role(role)
                        print(f"📡 Diffusion du dernier coup: {move_part}")
                        broadcast_to_tcp_clients(move_part, exclude_socket=sender_socket, include_bridges=True)
                        
                        # Then broadcast game end
                        game_end_msg = f"2|{winner_code}"
                        print(f"🏁 Fin de partie: {game_end_msg}")
                        broadcast_to_tcp_clients(game_end_msg, include_bridges=True)
                        
                    elif response.startswith("1|"):
                        # Special case: automatic Black move from init (code 0) - broadcast to ALL clients including P1
                        if response.endswith("|B") and message.strip() == "0":
                            # This is the automatic first Black move from init - send to ALL clients so they can sync their board state
                            print(f"📡 Diffusion du coup automatique Black à TOUS les clients: {response}")
                            broadcast_to_tcp_clients(response, include_bridges=True)
                        else:
                            # Normal move - exclude sender role (standard protocol)
                            sender_socket = get_socket_for_role(role)
                            print(f"📡 Diffusion du coup aux adversaires (excluant rôle {role}): {response}")
                            broadcast_to_tcp_clients(response, exclude_role=role, include_bridges=True)  # Use exclude_role instead of exclude_socket
                    elif response.startswith("2|"):
                        # This is a game end - send to all clients
                        print(f"🏁 Fin de partie: {response}")
                        broadcast_to_tcp_clients(response, include_bridges=True)
                    else:
                        # Direct response to sender only (errors, etc.)
                        print(f"📤 Réponse à {addr} ({role}): {response}")
                        send_tcp_message(client_socket, response)
                
    except socket.timeout:
        print(f"⏰ Timeout pour client {addr} ({role}) après 1 minute")
        # Gérer timeout selon protocole
        error_counts['timeout'] += 1
        if error_counts['timeout'] >= 2:
            print(f"💥 Client {addr} ({role}): 2 timeouts - abandon automatique")
            try:
                send_tcp_message(client_socket, "-7")  # Abandon après 2 timeouts
            except:
                pass
        else:
            print(f"📤 Envoi signal timeout à {addr} ({role})")
            try:
                send_tcp_message(client_socket, "4")  # Signal timeout
            except:
                pass
    except ConnectionResetError:
        print(f"🔌 Connexion réinitialisée par {addr} ({role})")
    except Exception as e:
        print(f"❌ Erreur avec client {addr} ({role}): {e}")
        
    finally:
        # Clean up
        print(f"🧹 Nettoyage de la connexion {addr} ({role})")
        try:
            client_socket.close()
        except:
            pass
        
        if client_socket in client_connections:
            client_connections.remove(client_socket)
        

        
        # Remove from players dict
        if client_socket in network_game_state['players']:
            del network_game_state['players'][client_socket]
        
        # If we have no connections left, deactivate the game
        if len(client_connections) < 1:
            network_game_state['game_active'] = False
            print("⚠️ Aucune connexion - Jeu désactivé")
        
        print(f"📊 Clients restants: {len(client_connections)}")

def send_tcp_message(sock, message):
    """Sends a raw message to a TCP socket, ensuring it ends with a newline."""
    try:
        if not message.endswith('\n'):
            message += '\n'
        
        # Set a longer timeout for sending to handle AI delays
        sock.settimeout(30.0)  # 30 seconds timeout for sending (was 5)
        sock.sendall(message.encode('utf-8'))
        sock.settimeout(None)  # Reset to blocking mode for receives
        
    except socket.timeout:
        print(f"❌ Timeout sending TCP message: {message.strip()}")
        # Remove the problematic connection
        if sock in client_connections:
            client_connections.remove(sock)
            print(f"🧹 Removed timed-out connection from client list")
    except ConnectionResetError:
        print(f"❌ Connection reset while sending TCP message: {message.strip()}")
        if sock in client_connections:
            client_connections.remove(sock)
            print(f"🧹 Removed reset connection from client list")
    except BrokenPipeError:
        print(f"❌ Broken pipe while sending TCP message: {message.strip()}")
        if sock in client_connections:
            client_connections.remove(sock)
            print(f"🧹 Removed broken connection from client list")
    except Exception as e:
        print(f"❌ Error sending TCP message '{message.strip()}': {e}")
        if sock in client_connections:
            client_connections.remove(sock)
            print(f"🧹 Removed failed connection from client list")

def is_valid_move_format(move):
    """Check if move is in correct format (e.g., 'A1', 'H8', 'NONE')"""
    if move == 'NONE':
        return True
    if len(move) != 2:
        return False
    col = move[0]
    row = move[1]
    return (col in 'ABCDEFGH' and row in '12345678')

def get_socket_for_role(role):
    """Get the socket connection for a specific role (P1 or P2)"""
    for sock, sock_role in network_game_state.get('players', {}).items():
        if sock_role == role:
            return sock
    return None

def broadcast_to_tcp_clients(message, exclude_socket=None, exclude_role=None, include_bridges=False):
    """Broadcast message to all TCP clients except the sender role and optionally bridge connections"""
    if not message:
        return
    
    # Create a copy of the list to avoid modification during iteration
    clients_copy = client_connections[:]
    
    # Instead of tracking bridge sockets, identify them by IP address
    # Bridge connections come from localhost (127.0.0.1), real clients from external IPs
    recipients = []
    bridge_count = 0
    direct_count = 0
    
    for sock in clients_copy:
        # Skip if this is the excluded socket
        if sock == exclude_socket:
            continue
            
        # Skip if this socket belongs to the excluded role
        if exclude_role and sock in network_game_state.get('players', {}):
            sock_role = network_game_state['players'][sock]
            if sock_role == exclude_role:
                continue
            
        # Get the peer address to determine if it's a bridge connection
        try:
            peer_addr = sock.getpeername()
            if peer_addr[0] == '127.0.0.1':  # This is a bridge connection
                bridge_count += 1
                if include_bridges:
                    # Include bridge connections for IA vs IA mode
                    recipients.append(sock)
                else:
                    # Skip broadcasting to bridge connections - they'll get it via WebSocket
                    continue
            else:
                # This is a direct TCP connection
                recipients.append(sock)
                direct_count += 1
        except:
            # If we can't get peer address, treat as direct connection
            recipients.append(sock)
            direct_count += 1
    
        print(f"🔄 Broadcasting to {len(recipients)} direct TCP clients (excluding sender and bridge connections): {message.strip()}")
    print(f"   Total clients: {len(clients_copy)}, Bridge clients: {bridge_count}, Direct clients: {direct_count}")
    
    failed_connections = []
    
    for i, client_socket in enumerate(clients_copy):
        # Check for exclusions
        if client_socket == exclude_socket:
            print(f"  ✗ Client {i+1}: EXCLUDED (sender socket)")
            continue
            
        if exclude_role and client_socket in network_game_state.get('players', {}):
            sock_role = network_game_state['players'][client_socket]
            if sock_role == exclude_role:
                try:
                    peer_addr = client_socket.getpeername()
                    print(f"  ✗ Client {i+1} ({peer_addr[0]}): EXCLUDED (sender role {exclude_role})")
                except:
                    print(f"  ✗ Client {i+1}: EXCLUDED (sender role {exclude_role})")
                continue
            
        try:
            peer_addr = client_socket.getpeername()
            if peer_addr[0] == '127.0.0.1':  # Bridge connection
                if include_bridges:
                    # Check if this bridge should be excluded by role
                    should_exclude = False
                    if exclude_role and client_socket in network_game_state.get('players', {}):
                        sock_role = network_game_state['players'][client_socket]
                        if sock_role == exclude_role:
                            should_exclude = True
                    
                    if should_exclude:
                        print(f"  ✗ BRIDGE Client {i+1} ({peer_addr[0]}): EXCLUDED (sender role {exclude_role})")
                    else:
                        print(f"  → BRIDGE TCP Client {i+1} ({peer_addr[0]}): {message.strip()}")
                        send_tcp_message(client_socket, message)
                else:
                    print(f"  ✗ Client {i+1}: EXCLUDED (bridge connection from {peer_addr[0]} - will receive via WebSocket)")
            else:  # Direct TCP connection
                print(f"  → Direct TCP Client {i+1} ({peer_addr[0]}): {message.strip()}")
                send_tcp_message(client_socket, message)
        except Exception as e:
            # Either getpeername failed or send failed
            try:
                # Try to send anyway if getpeername failed
                print(f"  → TCP Client {i+1} (unknown addr): {message.strip()}")
                send_tcp_message(client_socket, message)
            except Exception as send_e:
                print(f"  ✗ TCP Client {i+1}: Connection failed ({send_e}), marking for removal")
                failed_connections.append(client_socket)
    
    # Clean up failed connections
    for failed_sock in failed_connections:
        if failed_sock in client_connections:
            client_connections.remove(failed_sock)
            print(f"🧹 Removed failed connection from client list")
        

            
        # Also clean up from players dict if needed
        if failed_sock in network_game_state.get('players', {}):
            del network_game_state['players'][failed_sock]
    
    # Update game state if we have no connections left
    if len(client_connections) < 1 and network_game_state.get('game_active', False):
        network_game_state['game_active'] = False
        print("⚠️ Game deactivated due to no connections after broadcast cleanup")
        print(f"📊 Remaining clients: {len(client_connections)}")

def process_protocol_message(message, role):
    """Process network game messages using the specified protocol format"""
    global network_game_state
    
    parts = message.split('|')
    if not parts:
        return "-5"  # Message misunderstood
    
    try:
        code = int(parts[0])
    except ValueError:
        return "-5"  # Message misunderstood
    
    if code == 0:  # Initialize game
        print(f"🔥 [DEBUG] Received game initialization request from {role}")
        print(f"🔥 [DEBUG] Current client connections: {len(client_connections)}")
        print(f"🔥 [DEBUG] Game active: {network_game_state.get('game_active', False)}")
        
        # For WebSocket communication, we can have 1 connection (the bridge)
        # For direct TCP, we need 2 connections
        # Always allow initialization if we have at least 1 connection
        if len(client_connections) < 1:
            print(f"⚠️ Aucun client connecté")
            return "-2"  # Internal error - no clients connected
        
        # Force initialization regardless of current state
        game_instances['network_game'] = GameManager()
        print("Force-initialized network game instance")
        
        # Reset turn management
        network_game_state['current_turn'] = 'B'  # Black always starts
        network_game_state['game_active'] = True
        print(f"✅ Jeu initialisé manuellement suite à la demande de {role}. Tour actuel: {network_game_state['current_turn']}")
        
        # Automatically make Black's first move
        game = game_instances['network_game']
        try:
            print(f"🔥 [DEBUG] About to make Black's automatic first move")
            # Set current player to Black and get AI move
            from src.othello_engine import Player
            game.board.current_player = Player.BLACK
            print(f"🔥 [DEBUG] Set current player to BLACK")
            
            ai_move = game.get_ai_move('hard')
            print(f"🔥 [DEBUG] AI move result: {ai_move}")
            
            if ai_move and ai_move != 'NONE':
                # ai_move is already in notation format (e.g., "D3")
                move_notation = ai_move
                
                # The move has already been applied by get_ai_move()
                network_game_state['current_turn'] = 'W'  # Switch to White
                
                print(f"🤖 Black AI automatically played first move: {move_notation}")
                return f"1|{move_notation}|B"  # Return Black's first move
            else:
                print("⚠️ Black AI could not find a valid first move")
                return "-2"  # Internal error
        except Exception as e:
            print(f"❌ Error making Black's automatic first move: {e}")
            import traceback
            traceback.print_exc()
            return "-2"  # Internal error
    
    elif code == 1:  # Play move
        if len(parts) != 3:
            return "-5"  # Incorrect format
        
        move_notation = parts[1].upper()  # Ensure uppercase
        player = parts[2].upper()  # Ensure uppercase (B or W)
        
        if player not in ['B', 'W']:
            return "-3"  # Illegal move
        
        # Validate move format
        if not is_valid_move_format(move_notation):
            return "-5"  # Message misunderstood - invalid format
        
        # Auto-activate game if we have at least 1 connection (WebSocket bridge or direct TCP)
        if not network_game_state['game_active'] and len(client_connections) >= 1:
            print(f"🔄 Auto-activation du jeu pour {role} ({player})")
            if 'network_game' not in game_instances:
                game_instances['network_game'] = GameManager()
            network_game_state['game_active'] = True
            network_game_state['current_turn'] = 'B'  # Black always starts
            print(f"✅ Jeu auto-activé. Tour actuel: {network_game_state['current_turn']}")
        
        # Check if game is active
        if not network_game_state['game_active']:
            print(f"Game not active, rejecting move from {role} ({player})")
            return "-3"  # Illegal move - game not active
        
        # Validate role vs player mapping
        expected_player = 'B' if role == 'P1' else 'W'
        if player != expected_player:
            print(f"Role mismatch! {role} tried to play as {player}, expected {expected_player}")
            return "-3"  # Illegal move - wrong role
        
        # Check turn
        if player != network_game_state['current_turn']:
            print(f"Wrong turn! Expected {network_game_state['current_turn']}, got {player} from {role}")
            return "-3"  # Illegal move - not your turn!
        
        print(f"Valid turn: {player} from {role} (expected: {network_game_state['current_turn']})")
        
        if move_notation == "NONE":
            # Player skips turn - check if they actually can play
            game = game_instances.get('network_game')
            if game:
                from src.othello_engine import Player
                player_enum = Player.BLACK if player == 'B' else Player.WHITE
                valid_moves = game.board.get_valid_moves(player_enum)
                if valid_moves:
                    print(f"⚠️ {player} tried to pass but has valid moves: {[m.to_notation() for m in valid_moves]}")
                    return "-3"  # Illegal move - can't skip when moves available
                else:
                    # Valid skip - switch turns
                    network_game_state['current_turn'] = 'W' if player == 'B' else 'B'
                    print(f"Player {player} passed. New turn: {network_game_state['current_turn']}")
                    
                    # Check if next player has moves
                    next_player_enum = Player.WHITE if network_game_state['current_turn'] == 'W' else Player.BLACK
                    opponent_moves = game.board.get_valid_moves(next_player_enum)
                    if not opponent_moves:
                        # Game over - neither player can move
                        print(f"Game over detected after {player} NONE")
                        network_game_state['game_active'] = False
                        winner = game.board.get_winner()
                        if winner:
                            winner_code = winner.value
                        else:
                            winner_code = "NONE"  # Draw
                        return f"2|{winner_code}"
                    else:
                        # Opponent can play - broadcast the NONE move
                        return f"1|NONE|{player}"
            return "-2"  # Internal error
        
        # Handle regular move
        game = game_instances.get('network_game')
        if not game:
            print("⚠️ Network game instance not found, creating new one")
            game = GameManager()
            game_instances['network_game'] = game
        
        # Make the move using GameManager
        result = game.make_move(move_notation, player)
        
        if result['success']:
            # Move successful - switch turns
            network_game_state['current_turn'] = 'W' if player == 'B' else 'B'
            print(f"Move {move_notation} by {player} successful. New turn: {network_game_state['current_turn']}")
            
            # Mémoriser le coup validé pour récupération
            network_game_state['last_moves'][role] = f"1|{move_notation}|{player}"
            network_game_state['move_history'].append(f"1|{move_notation}|{player}")
            
            # Check if next player has valid moves
            from src.othello_engine import Player
            next_player_enum = Player.WHITE if network_game_state['current_turn'] == 'W' else Player.BLACK
            next_valid_moves = game.board.get_valid_moves(next_player_enum)
            
            if not next_valid_moves:
                # Next player has no moves - check if current player can play again
                current_player_enum = Player.BLACK if player == 'B' else Player.WHITE
                current_valid_moves = game.board.get_valid_moves(current_player_enum)
                
                if current_valid_moves:
                    # Next player must pass - automatically handle it
                    next_player_code = 'W' if player == 'B' else 'B'
                    print(f"Next player {next_player_code} has no moves - automatic pass")
                    
                    # Switch back to current player
                    network_game_state['current_turn'] = player
                    print(f"After automatic pass, {player} plays again.")
                    
                    # Return the move to be broadcast
                    return f"1|{move_notation}|{player}"
                else:
                    # Game over - no one can move
                    # But we need to broadcast the move first, then handle game over
                    print(f"Game over detected - no valid moves for either player")
                    network_game_state['game_active'] = False
                    
                    # Mark that we need to send game over after this move
                    # Return special format to indicate both move and game end
                    winner = game.board.get_winner()
                    if winner:
                        winner_code = winner.value
                    else:
                        winner_code = "NONE"
                    return f"1|{move_notation}|{player}|GAME_END|{winner_code}"
            

            # Normal move - return to be broadcast by caller
            # Game end will only happen when both players consecutively pass (NONE)
            # Even if board is full, we need to follow the protocol: let opponent try to play first
            return f"1|{move_notation}|{player}"
        else:
            print(f"Invalid move {move_notation} by {player}: {result.get('message', 'Unknown error')}")
            return "-3"  # Illegal move
    
    elif code == 2:  # End of game
        if len(parts) != 2:
            return "-5"  # Incorrect format
        
        winner = parts[1].upper()
        if winner not in ['B', 'W', 'NONE']:
            return "-5"  # Incorrect format
        
        print(f"Game end claimed by {role} with winner: {winner}")
        
        # Verify the game is actually over and winner is correct
        game = game_instances.get('network_game')
        if game and game.is_game_over():
            actual_winner = game.board.get_winner()
            actual_winner_code = actual_winner.value if actual_winner else "NONE"
            
            if winner == actual_winner_code:
                network_game_state['game_active'] = False
                return None  # Correct game end, no response needed
            else:
                return "-5"  # Wrong winner claimed
        else:
            return "-5"  # Game not actually over
    
    elif code == 3:  # Resign
        # Player resigns - opponent wins
        opponent_wins = 'W' if role == 'P1' else 'B'  # P1 is Black, so if P1 resigns, White wins
        network_game_state['game_active'] = False
        print(f"{role} resigned, {opponent_wins} wins")
        return f"2|{opponent_wins}"
    
    elif code == 4:  # Timeout claim
        # Player claims opponent timed out - they win
        claimer_wins = 'B' if role == 'P1' else 'W'  # P1 is Black
        network_game_state['game_active'] = False
        print(f"{role} claimed timeout, {claimer_wins} wins")
        return f"2|{claimer_wins}"
    
    elif code == -6:  # Move recovery request
        print(f"Demande de récupération de coup perdu par {role}")
        
        # Vérifier si on a un dernier coup validé pour ce rôle
        if role in network_game_state['last_moves']:
            last_move = network_game_state['last_moves'][role]
            parts = last_move.split('|')
            if len(parts) == 3:
                move_notation = parts[1]
                player = parts[2]
                print(f"📤 Récupération coup pour {role}: {move_notation} par {player}")
                return f"-6|{move_notation}|{player}"
        
        # Si aucun coup à récupérer, retourner le dernier coup de l'historique général
        if network_game_state['move_history']:
            last_global_move = network_game_state['move_history'][-1]
            parts = last_global_move.split('|')
            if len(parts) == 3:
                move_notation = parts[1]
                player = parts[2]
                print(f"📤 Récupération dernier coup global pour {role}: {move_notation} par {player}")
                return f"-6|{move_notation}|{player}"
        
        print(f"❌ Aucun coup à récupérer pour {role}")
        return "-5"  # Aucun coup à récupérer
    
    # Handle response codes that don't need responses
    elif code in [-1, -2, -3, -5, -7]:
        print(f"Received response code {code} from {role}")
        return None  # No response needed for response codes
    
    else:
        print(f"Unknown protocol code {code} from {role}")
        return "-5"  # Unknown code

def process_network_message(message, role):
    """Process network game messages (legacy JSON format for WebSocket bridge)"""
    msg_type = message.get('type')
    
    if msg_type == 'init_game':
        # Convert to protocol format
        return process_protocol_message("0", role)
    
    elif msg_type == 'move':
        move_notation = message.get('move', '').upper()
        player = message.get('player', '').upper()
        protocol_message = f"1|{move_notation}|{player}"
        
        response = process_protocol_message(protocol_message, role)
        
        # Convert response back to JSON for WebSocket clients
        if response:
            if response.startswith("1|"):  # Move broadcast
                parts = response.split('|')
                if len(parts) == 3:
                    return {
                        "type": "opponent_move",
                        "move": parts[1],
                        "player": parts[2]
                    }
            elif response.startswith("2|"):  # Game end
                parts = response.split('|')
                winner = parts[1] if len(parts) > 1 else "NONE"
                return {"type": "game_over", "winner": winner}
            elif response == "-1":
                return {"type": "game_ready", "message": "Game initialized"}
            elif response == "-3":
                return {"type": "illegal_move", "message": "Invalid move"}
            elif response == "-5":
                return {"type": "message_misunderstood", "message": "Message not understood"}
        
        return None
    
    elif msg_type == 'resign':
        response = process_protocol_message("3", role)
        if response and response.startswith("2|"):
            parts = response.split('|')
            winner = parts[1] if len(parts) > 1 else "NONE"
            return {"type": "game_over", "winner": winner}
        return {"type": "opponent_resigned"}
    
    elif msg_type == 'timeout':
        response = process_protocol_message("4", role)
        if response and response.startswith("2|"):
            parts = response.split('|')
            winner = parts[1] if len(parts) > 1 else "NONE"
            return {"type": "game_over", "winner": winner}
        return {"type": "timeout_claimed"}
    
    return None

@app.route('/api/network/start-server', methods=['POST'])
def start_network_server():
    global tcp_server_socket, tcp_server_thread
    
    try:
        data = request.get_json()
        port = data.get('port', 4321)
        
        # Create TCP server socket
        tcp_server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        tcp_server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        tcp_server_socket.bind(('0.0.0.0', port))  # Listen on all interfaces
        tcp_server_socket.listen(2)  # Max 2 clients for Othello
        
        # Start accept thread
        tcp_server_thread = threading.Thread(target=accept_connections)
        tcp_server_thread.daemon = True
        tcp_server_thread.start()
        
        # Get local IP for display
        local_ip = get_local_ip()
        
        return jsonify({
            'success': True,
            'message': f'Server started on {local_ip}:{port}',
            'ip': local_ip,
            'port': port
        })
        
    except Exception as e:
        print(f"Error starting server: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/network/stop-server', methods=['POST'])
def stop_network_server():
    """Stop network game server"""
    global server_socket, client_connections
    
    try:
        if server_socket:
            server_socket.close()
            server_socket = None
        
        for client in client_connections[:]:
            try:
                client.close()
            except:
                pass
        client_connections.clear()
        
        return jsonify({'success': True, 'message': 'Server stopped'})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

# Legacy functions for backward compatibility with existing JavaScript
def initial_board():
    """Get initial board state (legacy)"""
    game = GameManager()
    board_state = game.get_game_state()['board']
    # Convert to the format expected by the client
    result = []
    for row in board_state:
        result_row = []
        for cell in row:
            if cell == 'B':
                result_row.append('black')
            elif cell == 'W':
                result_row.append('white')
            else:
                result_row.append(None)
        result.append(result_row)
    return result

def get_opponent(player):
    """Get opponent player (legacy)"""
    return 'white' if player == 'black' else 'black'

def is_valid_move(board, row, col, player):
    """Check if move is valid (legacy)"""
    # Convert legacy format to new format
    from src.othello_engine import OthelloBoard, Player as EnginePlayer
    
    engine_board = OthelloBoard()
    # Convert board
    for r in range(8):
        for c in range(8):
            if board[r][c] == 'black':
                engine_board.board[r][c] = EnginePlayer.BLACK
            elif board[r][c] == 'white':
                engine_board.board[r][c] = EnginePlayer.WHITE
    
    player_enum = EnginePlayer.BLACK if player == 'black' else EnginePlayer.WHITE
    return engine_board.is_valid_move(row, col, player_enum)

def get_flips(board, row, col, player):
    """Get pieces to flip (legacy)"""
    from src.othello_engine import OthelloBoard, Player as EnginePlayer
    
    engine_board = OthelloBoard()
    # Convert board
    for r in range(8):
        for c in range(8):
            if board[r][c] == 'black':
                engine_board.board[r][c] = EnginePlayer.BLACK
            elif board[r][c] == 'white':
                engine_board.board[r][c] = EnginePlayer.WHITE
    
    player_enum = EnginePlayer.BLACK if player == 'black' else EnginePlayer.WHITE
    return engine_board.get_pieces_to_flip(row, col, player_enum)

def parse_message(data):
    """Parse incoming network message (legacy)"""
    try:
        return json.loads(data)
    except:
        return None

def format_message(msg_type, **kwargs):
    """Format outgoing network message (legacy)"""
    message = {"type": msg_type}
    message.update(kwargs)
    return json.dumps(message)

def get_local_ip():
    """Get the local IP address of the machine"""
    try:
        # Connect to a remote server to determine local IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # Use Google's DNS server
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        return local_ip
    except Exception:
        try:
            # Fallback method
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)
            return local_ip
        except Exception:
            return "127.0.0.1"

def accept_connections():
    """Accepts incoming TCP connections and spawns threads for them."""
    global tcp_server_socket
    print("TCP Server is listening for connections...")
    while tcp_server_socket:
        try:
            client_sock, addr = tcp_server_socket.accept()
            print(f"Accepted connection from {addr}")

            if len(client_connections) >= 2:
                print("Max clients reached. Rejecting connection.")
                send_tcp_message(client_sock, "-2") # Server full
                client_sock.close()
                continue

            thread = threading.Thread(target=handle_client_connection, args=(client_sock, addr))
            thread.daemon = True
            thread.start()
        except Exception as e:
            if tcp_server_socket:
                print(f"Error accepting connections: {e}")
            break
    print("Stopped accepting connections.")

@app.route('/api/get-server-ip')
def get_server_ip():
    """Get the local IP address of the server"""
    try:
        local_ip = get_local_ip()
        return jsonify({
            'success': True,
            'ip': local_ip
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'ip': '127.0.0.1',
            'error': str(e)
        })

if __name__ == '__main__':
    socketio.run(app, debug=True, host='0.0.0.0', port=4322)
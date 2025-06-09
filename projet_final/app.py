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
try:
    from src.audio import obtenir_coordonnees, transcrire_parole
    VOICE_RECOGNITION_AVAILABLE = True
    print("✅ Offline voice recognition loaded (Raspberry Pi optimized)")
except ImportError as e:
    print(f"⚠️ Voice recognition modules not available: {e}")
    VOICE_RECOGNITION_AVAILABLE = False
import os

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

socketio = SocketIO(app, cors_allowed_origins="*")

# Global game instances for different clients
game_instances = {}
server_socket = None
client_connections = []
websocket_to_tcp_bridge = {}  # Map WebSocket session ID to TCP client socket

# Add turn management for network game - SIMPLIFIED
network_game_state = {
    'current_turn': 'B',  # B for Black (P1), W for White (P2)
    'game_active': False,
    'players': {},  # Will store socket -> role mapping (e.g., {socket: 'P1'})
    'last_moves': {},  # Maps role to last validated move for recovery
    'move_history': [],  # List of all valid moves for recovery
    'role_counter': 0  # Simple counter for role assignment
}

# Anti-duplicate message protection
last_sent_messages = {}  # Maps socket -> (message, timestamp)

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
        # For network games, ALWAYS use the server's authoritative game instance
        global network_game_manager
        game_for_ai = network_game_manager
        # Ensure the current player in the game manager is correctly set for the AI call
        game_for_ai.board.current_player = Player.BLACK if current_player == 'black' else Player.WHITE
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
    player_enum = Player.BLACK if current_player == 'black' else Player.WHITE
    
    print(f"🚀 IA suggestion calculation - Player requested: {current_player}")
    
    suggestion = game_for_ai.get_ai_suggestion_only(difficulty, player_enum)
    
    if suggestion:
        print(f"✅ IA suggests: {suggestion} for {current_player}")
        # Parse coordinates from notation for compatibility
        col = ord(suggestion[0]) - 65
        row = int(suggestion[1]) - 1
        return jsonify({
            'success': True,
            'move': suggestion,
            'move_coords': {'row': row, 'col': col}
        })
    else:
        print(f"❌ IA found no valid moves for {current_player}")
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
    hint_move = game.get_ai_suggestion_only(difficulty)  # ✅ N'applique PAS le coup
    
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
    """Handles a single TCP client's connection and all its messages - SIMPLIFIED"""
    global network_game_state
    
    print(f"🔗 Client TCP connecté: {addr}")
    
    # Add client to connections list
    client_connections.append(client_socket)
    
    # SIMPLIFIED role assignment: Just assign roles in order
    network_game_state['role_counter'] += 1
    if network_game_state['role_counter'] == 1:
        role = "P1"  # First client = Black
    elif network_game_state['role_counter'] == 2:
        role = "P2"  # Second client = White
    else:
        # Too many clients
        print(f"❌ Trop de clients ({network_game_state['role_counter']}) - rejet de {addr}")
        try:
            client_socket.send(b"-2\n")
            client_socket.close()
        except:
            pass
        client_connections.remove(client_socket)
        network_game_state['role_counter'] -= 1
        return
    
    # Store the mapping
    network_game_state['players'][client_socket] = role
    
    print(f"👤 Client {addr} assigné au rôle: {role} ({'Black' if role == 'P1' else 'White'})")
    print(f"📊 Total clients: {len(client_connections)}")
    
    if len(client_connections) >= 1:
        print("🎮 Prêt pour l'initialisation du jeu")
        print("⏳ En attente du message d'initialisation (code 0)")
    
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
                
                # Process message using SIMPLIFIED protocol logic
                response = process_protocol_message(message, role)
                
                if response is not None:
                    # Handle responses with SIMPLIFIED logic
                    if response in ["-3", "-5", "-2", "-7"]:
                        # Error codes - count and handle
                        if response in ["-3", "-5", "-2"]:
                            error_type = {"-3": "illegal_move", "-5": "malformed", "-2": "server_error"}[response]
                            error_counts[error_type] += 1
                            print(f"⚠️ Erreur {error_type} #{error_counts[error_type]} pour {addr} ({role})")
                            
                            if error_counts[error_type] >= 2:
                                print(f"💥 2 erreurs {error_type} - abandon pour {addr} ({role})")
                                send_tcp_message(client_socket, "-7")
                                break
                            else:
                                send_tcp_message(client_socket, response)
                        else:
                            # -7 abandon direct
                            send_tcp_message(client_socket, response)
                            break
                    
                    elif response.startswith("1|"):
                        # Move broadcast - send to ALL OTHER clients
                        simple_broadcast(response, exclude_role=role)
                    
                    elif response.startswith("2|"):
                        # Game end - send to ALL clients
                        simple_broadcast(response)
                    
                    elif response == "-1":
                        # Acknowledgment for game end - send only to sender
                        print(f"📤 Acknowledgment fin de jeu à {addr} ({role})")
                        send_tcp_message(client_socket, response)
                    
                    else:
                        # Direct response to sender (autres codes)
                        print(f"📤 Réponse directe à {addr} ({role}): {response}")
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
        # SIMPLIFIED cleanup
        print(f"🧹 Nettoyage connexion {addr} ({role})")
        
        try:
            client_socket.close()
        except:
            pass
        
        if client_socket in client_connections:
            client_connections.remove(client_socket)
        
        if client_socket in network_game_state['players']:
            del network_game_state['players'][client_socket]
            network_game_state['role_counter'] -= 1  # Decrement counter
        
        # Reset game if no clients
        if len(client_connections) == 0:
            print("🔄 Réinitialisation complète du jeu")
            network_game_state['game_active'] = False
            network_game_state['current_turn'] = 'B'
            network_game_state['role_counter'] = 0
            network_game_state['players'].clear()
            network_game_state['last_moves'].clear()
            network_game_state['move_history'].clear()
        
        print(f"📊 Clients restants: {len(client_connections)}")

def send_tcp_message(sock, message):
    """Sends a raw message to a TCP socket, ensuring it ends with a newline."""
    global last_sent_messages
    
    try:
        # ✅ ANTI-DUPLICATE: Check if same message was sent recently
        current_time = time.time()
        if sock in last_sent_messages:
            last_msg, last_time = last_sent_messages[sock]
            if last_msg == message.strip() and (current_time - last_time) < 1.0:  # 1 second protection
                print(f"🚫 [ANTI-DUPLICATE] Blocking duplicate message to {sock}: {message.strip()}")
                return
        
        # Record this message
        last_sent_messages[sock] = (message.strip(), current_time)
        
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
        # Clean up tracking
        if sock in last_sent_messages:
            del last_sent_messages[sock]
    except ConnectionResetError:
        print(f"❌ Connection reset while sending TCP message: {message.strip()}")
        if sock in client_connections:
            client_connections.remove(sock)
            print(f"🧹 Removed reset connection from client list")
        if sock in last_sent_messages:
            del last_sent_messages[sock]
    except BrokenPipeError:
        print(f"❌ Broken pipe while sending TCP message: {message.strip()}")
        if sock in client_connections:
            client_connections.remove(sock)
            print(f"🧹 Removed broken connection from client list")
        if sock in last_sent_messages:
            del last_sent_messages[sock]
    except Exception as e:
        print(f"❌ Error sending TCP message '{message.strip()}': {e}")
        if sock in client_connections:
            client_connections.remove(sock)
            print(f"🧹 Removed failed connection from client list")
        if sock in last_sent_messages:
            del last_sent_messages[sock]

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
    """Get the socket connection for a specific role (P1 or P2) - SIMPLIFIED"""
    for sock, sock_role in network_game_state.get('players', {}).items():
        if sock_role == role:
            return sock
    return None

def simple_broadcast(message, exclude_role=None):
    """SIMPLIFIED broadcast function - no complex bridge logic"""
    if not message or not client_connections:
        return
    
    print(f"📡 Diffusion: {message.strip()}")
    sent_count = 0
    failed_connections = []
    
    for client_socket in client_connections[:]:  # Copy to avoid modification during iteration
        client_role = network_game_state.get('players', {}).get(client_socket, 'Unknown')
        
        # Skip if this is the excluded role
        if exclude_role and client_role == exclude_role:
            print(f"  ✗ Client {client_role}: EXCLUDED (sender)")
            continue
        
        # Send message
        try:
            print(f"  → Client {client_role}: {message.strip()}")
            send_tcp_message(client_socket, message)
            sent_count += 1
        except Exception as e:
            print(f"  ✗ Client {client_role}: Échec ({e})")
            failed_connections.append(client_socket)
    
    # Clean up failed connections
    for failed_sock in failed_connections:
        if failed_sock in client_connections:
            client_connections.remove(failed_sock)
        if failed_sock in network_game_state.get('players', {}):
            del network_game_state['players'][failed_sock]
            network_game_state['role_counter'] -= 1
    
    print(f"📊 Diffusé à {sent_count} client(s)")

# ✅ REMOVED: broadcast_to_tcp_clients() - unused function that caused confusion
# All broadcasting now uses simple_broadcast() for clarity

def process_protocol_message(message, role):
    """SIMPLIFIED protocol message processing"""
    global network_game_state, network_game_manager
    
    parts = message.split('|')
    if not parts:
        return "-5"  # Message misunderstood
    
    try:
        code = int(parts[0])
    except ValueError:
        return "-5"  # Message misunderstood
    
    if code == 0:  # Initialize game
        print(f"🎮 Initialisation demandée par {role}")
        
        if len(client_connections) < 1:
            return "-2"  # No clients
        
        # SIMPLIFIED initialization
        network_game_manager = GameManager()
        network_game_state['current_turn'] = 'B'
        network_game_state['game_active'] = True
        network_game_state['last_moves'].clear()
        network_game_state['move_history'].clear()
        
        print(f"✅ Jeu initialisé par {role}")
        
        # 🚀 TCP Client (P2) a envoyé init - forward au Browser Server local via WebSocket
        if role == 'P2':  # TCP Client sent init to TCP Server
            print("🎯 TCP Client a envoyé init - signaling Browser Server local via WebSocket")
            # Signal the local Browser Server to start playing via WebSocket
            socketio.emit('game_initialized', {'message': 'Game initialized by TCP client, you can start playing'})
        
        return None  # No response for initialization
    
    elif code == 1:  # Play move - SIMPLIFIED
        if len(parts) != 3:
            return "-5"
        
        move_notation = parts[1].upper()
        player = parts[2].upper()
        
        if player not in ['B', 'W'] or not is_valid_move_format(move_notation):
            return "-5"
        
        # Check game state
        if not network_game_state.get('game_active', False):
            return "-3"  # Game not active
        
        # Check role mapping
        expected_player = 'B' if role == 'P1' else 'W'
        if player != expected_player:
            print(f"❌ Rôle incorrect: {role} a tenté {player}, attendu {expected_player}")
            return "-3"
        
        # Check turn
        if player != network_game_state['current_turn']:
            print(f"❌ Mauvais tour: attendu {network_game_state['current_turn']}, reçu {player}")
            return "-3"
        
        print(f"✅ Coup valide: {move_notation} par {player} ({role})")
        
        # Handle NONE (pass)
        if move_notation == "NONE":
            from src.othello_engine import Player as EnginePlayer
            player_enum = EnginePlayer.BLACK if player == 'B' else EnginePlayer.WHITE
            valid_moves = network_game_manager.board.get_valid_moves(player_enum)
            
            if valid_moves:
                print(f"⚠️ {player} a tenté de passer mais a des coups valides")
                return "-3"
            
            # Valid pass
            network_game_state['current_turn'] = 'W' if player == 'B' else 'B'
            print(f"✅ {player} passe - nouveau tour: {network_game_state['current_turn']}")
            
            # Check if opponent can play
            next_enum = EnginePlayer.WHITE if network_game_state['current_turn'] == 'W' else EnginePlayer.BLACK
            if not network_game_manager.board.get_valid_moves(next_enum):
                # Game over
                network_game_state['game_active'] = False
                winner = network_game_manager.board.get_winner()
                winner_code = winner.value if winner else "NONE"
                print(f"🏁 Fin de jeu après passe - gagnant: {winner_code}")
                return f"2|{winner_code}"
            
            return f"1|NONE|{player}"
        
        # Handle regular move
        result = network_game_manager.make_move(move_notation, player)
        
        if result['success']:
            # Switch turns
            network_game_state['current_turn'] = 'W' if player == 'B' else 'B'
            print(f"✅ Coup {move_notation} réussi - nouveau tour: {network_game_state['current_turn']}")
            
            # Check game end conditions
            from src.othello_engine import Player as EnginePlayer
            next_enum = EnginePlayer.WHITE if network_game_state['current_turn'] == 'W' else EnginePlayer.BLACK
            current_enum = EnginePlayer.BLACK if player == 'B' else EnginePlayer.WHITE
            
            if not network_game_manager.board.get_valid_moves(next_enum):
                if not network_game_manager.board.get_valid_moves(current_enum):
                    # Game over
                    network_game_state['game_active'] = False
                    winner = network_game_manager.board.get_winner()
                    winner_code = winner.value if winner else "NONE"
                    print(f"🏁 Fin de jeu - gagnant: {winner_code}")
                    return f"2|{winner_code}"
                else:
                    # Opponent must pass, current player continues
                    network_game_state['current_turn'] = player
                    print(f"⏭️ Adversaire passe automatiquement - {player} continue")
            
            return f"1|{move_notation}|{player}"
        else:
            print(f"❌ Coup invalide: {result.get('message', 'Erreur')}")
            return "-3"
    
    elif code == 2:  # End of game
        if len(parts) != 2:
            return "-5"  # Incorrect format
        
        winner = parts[1].upper()
        if winner not in ['B', 'W', 'NONE']:
            return "-5"  # Incorrect format
        
        print(f"🏁 Fin de jeu revendiquée par {role} avec gagnant: {winner}")
        
        # Verify the game is actually over and winner is correct
        if network_game_manager and network_game_manager.is_game_over():
            actual_winner = network_game_manager.board.get_winner()
            actual_winner_code = actual_winner.value if actual_winner else "NONE"
            
            if winner == actual_winner_code:
                network_game_state['game_active'] = False
                print(f"✅ Fin de jeu confirmée - gagnant: {winner}")
                return "-1"  # Acknowledgment for correct game end
            else:
                print(f"❌ Mauvais gagnant revendiqué: {winner} vs {actual_winner_code}")
                return "-5"  # Wrong winner claimed
        else:
            print(f"❌ Jeu pas vraiment terminé")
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

# ✅ REMOVED: process_network_message() - unused legacy JSON conversion function
# All network communication now uses the standard protocol format directly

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

@app.route('/api/voice/status')
def voice_status():
    """Check if voice recognition is available"""
    return jsonify({
        'available': VOICE_RECOGNITION_AVAILABLE,
        'mode': 'offline',
        'message': 'Offline voice recognition ready (Raspberry Pi optimized)' if VOICE_RECOGNITION_AVAILABLE else 'Voice recognition not available - missing dependencies (pyaudio, numpy)'
    })

@app.route('/api/voice/listen', methods=['POST'])
def voice_listen():
    """Listen for voice command and return coordinates (OFFLINE)"""
    if not VOICE_RECOGNITION_AVAILABLE:
        return jsonify({
            'success': False,
            'message': 'Voice recognition not available - missing dependencies (pyaudio, numpy)'
        })
    
    data = request.get_json()
    language = data.get('language', 'en-US')  # Paramètre conservé pour compatibilité
    timeout = data.get('timeout', 8)
    
    try:
        # Get coordinates from offline voice recognition
        coordinates = obtenir_coordonnees(langue=language)
        if coordinates:
            row, col = coordinates
            # Convert to chess notation (A1, B2, etc.)
            notation = chr(ord('A') + col) + str(row + 1)
            return jsonify({
                'success': True,
                'row': row,
                'col': col,
                'notation': notation,
                'mode': 'offline',
                'message': f'Move recognized (offline): {notation}'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Could not understand voice command. Try saying coordinates clearly: "C3", "E5", etc.'
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Voice recognition error: {str(e)}'
        })

@app.route('/api/voice/transcribe', methods=['POST'])
def voice_transcribe():
    """Simple voice transcription for debugging"""
    if not VOICE_RECOGNITION_AVAILABLE:
        return jsonify({
            'success': False,
            'message': 'Voice recognition not available'
        })
    
    data = request.get_json()
    language = data.get('language', 'en-US')
    timeout = data.get('timeout', 5)
    
    try:
        text = transcrire_parole(langue=language, timeout=timeout)
        return jsonify({
            'success': True if text else False,
            'text': text,
            'message': 'Transcription successful' if text else 'No speech detected'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Transcription error: {str(e)}'
        })

if __name__ == '__main__':
    socketio.run(app, debug=True, host='0.0.0.0', port=4322)
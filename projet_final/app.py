import asyncio
import json
import socket
import threading
import time
import uuid
from flask import Flask, render_template, request, jsonify, session
from flask_socketio import SocketIO, emit
from src.othello_engine import GameManager, Player
from src.othello_ai_wrapper import HardAIWrapper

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
    'players': {}  # Will store role assignments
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
    data = request.get_json()
    difficulty = data.get('difficulty', 'medium')
    
    game = get_game_instance()
    if not game:
        return jsonify({'error': 'No active game'}), 400
    
    if difficulty == 'hard':
        ai_player = HardAIWrapper()
    elif difficulty == 'medium':
        ai_player = MediumAI()
    else:
        ai_player = EasyAI()
    
    move = ai_player.get_move(game.board, game.board.current_player)
    if move:
        game.board.make_move(move.row, move.col, move.player)
        return jsonify({
            'success': True,
            'move': move.to_notation(),
            'game_state': game.board.to_dict()
        })
    
    return jsonify({'error': 'No valid moves available'}), 400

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
                if ws_sid in websocket_to_tcp_bridge: del websocket_to_tcp_bridge[ws_sid]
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
    print(f"🔗 Client TCP connecté: {addr}")
    
    # Add client to connections list
    client_connections.append(client_socket)
    
    # Assign role based on connection order
    client_index = len(client_connections) - 1
    role = "P1" if client_index == 0 else "P2"
    
    print(f"👤 Rôle assigné au client {addr}: {role}")
    
    # Send role assignment according to protocol
    send_tcp_message(client_socket, f"-1|{role}")
    
    buffer = ""
    
    try:
        while True:
            # Receive data
            data = client_socket.recv(1024)
            if not data:
                print(f"🔌 Client {addr} ({role}) déconnecté")
                break
            
            # Decode and add to buffer
            buffer += data.decode('utf-8')
            
            # Process complete messages (ending with \n)
            while '\n' in buffer:
                message, buffer = buffer.split('\n', 1)
                message = message.strip()
                
                if not message:
                    continue
                
                print(f"📨 Message reçu de {addr} ({role}): {message}")
                
                # Process message using existing protocol logic
                response = process_protocol_message(message, role)
                
                if response is not None:
                    if response.startswith("1|"):
                        # This is a move broadcast - send to all clients
                        print(f"📡 Diffusion du coup: {response}")
                        broadcast_to_tcp_clients(response, exclude_socket=client_socket)
                    elif response.startswith("2|"):
                        # This is a game end - send to all clients
                        print(f"🏁 Fin de partie: {response}")
                        broadcast_to_tcp_clients(response)
                    else:
                        # Direct response to sender only
                        print(f"📤 Réponse à {addr} ({role}): {response}")
                        send_tcp_message(client_socket, response)
                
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
        
        print(f"📊 Clients restants: {len(client_connections)}")

def send_tcp_message(sock, message):
    """Sends a raw message to a TCP socket, ensuring it ends with a newline."""
    try:
        if not message.endswith('\n'):
            message += '\n'
        sock.sendall(message.encode('utf-8'))
    except Exception as e:
        print(f"Error sending TCP message: {e}")

def is_valid_move_format(move):
    """Check if move is in correct format (e.g., 'A1', 'H8', 'NONE')"""
    if move == 'NONE':
        return True
    if len(move) != 2:
        return False
    col = move[0]
    row = move[1]
    return (col in 'ABCDEFGH' and row in '12345678')

def broadcast_to_tcp_clients(message, exclude_socket=None):
    """Broadcast message to all TCP clients except the sender"""
    if not message:
        return
    
    for client_socket in client_connections[:]:  # Copy list to avoid modification during iteration
        if client_socket != exclude_socket:
            try:
                send_tcp_message(client_socket, message)
            except:
                # Remove dead connections
                if client_socket in client_connections:
                    client_connections.remove(client_socket)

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
        print(f"Received game initialization from {role}")
        # Initialize shared game for network play
        if 'network_game' not in game_instances:
            game_instances['network_game'] = GameManager()
            print("Created network game instance")
        else:
            # Reset existing game to initial state
            game_instances['network_game'].reset_game()
            print("Reset existing network game instance")
        
        # Reset turn management
        network_game_state['current_turn'] = 'B'  # Black always starts
        network_game_state['game_active'] = True
        print(f"Game initialized successfully for {role}. Current turn: {network_game_state['current_turn']}")
        print("P2 has initialized the game. P1 should now play the first move.")
        
        # Find P1 client and trigger first move via a special internal message
        for i, client in enumerate(client_connections[:]):
            if i == 0:  # First connected client is P1
                try:
                    # Send a signal to P1 that it should play the first move
                    trigger_message = "PLAY_FIRST"
                    print(f"Sending first move trigger to P1: {trigger_message}")
                    client.send(trigger_message.encode() + b'\n')
                except Exception as e:
                    print(f"Failed to send first move trigger to P1: {e}")
        
        # NO RESPONSE to P2 - P1 will play the first move as response to initialization
        return None
    
    elif code == 1:  # Play move
        if len(parts) != 3:
            return "-5"  # Incorrect format
        
        move_notation = parts[1].upper()  # Ensure uppercase
        player = parts[2].upper()  # Ensure uppercase (B or W)
        
        if player not in ['B', 'W']:
            return "-3"  # Illegal move
        
        # CHECK TURN - This is the key fix!
        if not network_game_state['game_active']:
            print(f"Game not active, rejecting move from {role} ({player})")
            return "-3"  # Illegal move - game not active
        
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
                        winner = game.get_winner()
                        if winner:
                            winner_code = winner.value
                        else:
                            winner_code = "NONE"  # Draw
                        return f"2|{winner_code}"  # End of game message
                    else:
                        # Opponent can play - broadcast the NONE move
                        return f"1|NONE|{player}"
            return "-2"  # Internal error
        
        # Handle regular move
        game = game_instances.get('network_game')
        if not game:
            game = GameManager()
            game_instances['network_game'] = game
        
        # Make the move
        from src.othello_engine import Player
        player_enum = Player.BLACK if player == 'B' else Player.WHITE
        
        # Use GameManager's make_move with notation
        result = game.make_move(move_notation, player)
        
        if result['success']:
            # Move successful - switch turns
            network_game_state['current_turn'] = 'W' if player == 'B' else 'B'
            print(f"Move {move_notation} by {player} successful. New turn: {network_game_state['current_turn']}")
            
            # Check if next player has valid moves
            next_player_enum = Player.WHITE if network_game_state['current_turn'] == 'W' else Player.BLACK
            next_valid_moves = game.board.get_valid_moves(next_player_enum)
            
            if not next_valid_moves:
                # Next player has no moves - check if current player can play again
                current_player_enum = player_enum
                current_valid_moves = game.board.get_valid_moves(current_player_enum)
                
                if current_valid_moves:
                    # Current player can play again - switch back
                    network_game_state['current_turn'] = player
                    print(f"Next player has no moves. {player} plays again.")
                else:
                    # Game over - no one can move
                    print(f"Game over - no valid moves for either player")
                    network_game_state['game_active'] = False
                    winner = game.board.get_winner()
                    if winner:
                        winner_code = winner.value
                    else:
                        winner_code = "NONE"
                    return f"2|{winner_code}"
            
            # Broadcast move to all clients
            broadcast_message = f"1|{move_notation}|{player}"
            return broadcast_message
        else:
            print(f"Invalid move {move_notation} by {player}")
            return "-3"  # Illegal move
    
    elif code == 2:  # End of game
        if len(parts) != 2:
            return "-5"  # Incorrect format
        
        winner = parts[1].upper()
        if winner not in ['B', 'W', 'NONE']:
            return "-5"  # Incorrect format
        
        print(f"Game ended with winner: {winner}")
        network_game_state['game_active'] = False
        # Simply acknowledge the game end - no more responses
        return "-1"
    
    elif code == 3:  # Resign
        # Player resigns - opponent wins
        opponent = 'W' if role == 'P1' else 'B'  # P1 is typically Black
        network_game_state['game_active'] = False
        return f"2|{opponent}"
    
    elif code == 4:  # Timeout
        # Player claims timeout - they win
        winner = 'B' if role == 'P1' else 'W'  # P1 is typically Black
        network_game_state['game_active'] = False
        return f"2|{winner}"
    
    elif code == -1:  # OK response
        return None  # No response needed for OK
    
    elif code == -6:  # Move lost
        if len(parts) != 3:
            return "-5"  # Incorrect format
        
        move_notation = parts[1].upper()
        player = parts[2].upper()
        
        # Re-process the lost move
        return process_protocol_message(f"1|{move_notation}|{player}", role)
    
    # Handle other response codes (-2, -3, -5, -7) - no response needed
    elif code in [-2, -3, -5, -7]:
        return None
    
    else:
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
                send_tcp_message(client_sock, "-2\n") # Server full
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
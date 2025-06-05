import asyncio
import json
import socket
import threading
import time
import uuid
from flask import Flask, render_template, request, jsonify, session
from flask_socketio import SocketIO, emit
from othello_engine import GameManager, Player

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'
socketio = SocketIO(app, cors_allowed_origins="*")

# Global game instances for different clients
game_instances = {}
server_socket = None
client_connections = []
websocket_to_tcp_bridge = {}  # Map WebSocket session ID to TCP client socket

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

# WebSocket Bridge - Permet aux clients web de se connecter au serveur TCP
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
    """Connect WebSocket client to TCP server"""
    try:
        host = data.get('host', 'localhost')
        port = data.get('port', 4321)
        
        # Create TCP connection
        tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        tcp_socket.connect((host, port))
        
        # Store the bridge
        websocket_to_tcp_bridge[request.sid] = tcp_socket
        
        # Start receiving TCP messages in background
        def tcp_receiver(ws_sid):  # Pass WebSocket session ID as parameter
            try:
                while True:
                    # Read until newline (like TCP server sends)
                    message_data = b''
                    while True:
                        chunk = tcp_socket.recv(1)
                        if not chunk:
                            return
                        if chunk == b'\n':
                            break
                        message_data += chunk
                    
                    if not message_data:
                        break
                    
                    # Message is in pipe format, parse it
                    message_str = message_data.decode().strip()
                    print(f"TCP Bridge received: {message_str}")
                    
                    # Convert pipe format to JSON for WebSocket client
                    json_message = convert_pipe_to_json(message_str)
                    
                    # Forward to WebSocket client using socketio.emit instead of emit
                    socketio.emit('tcp_message', json_message, room=ws_sid)
                    
            except Exception as e:
                print(f"TCP receiver error for {ws_sid}: {e}")
                socketio.emit('tcp_error', {'error': str(e)}, room=ws_sid)
            finally:
                # Clean up
                if ws_sid in websocket_to_tcp_bridge:
                    del websocket_to_tcp_bridge[ws_sid]
                socketio.emit('tcp_disconnected', room=ws_sid)
        
        # Pass the current session ID to the thread
        tcp_thread = threading.Thread(target=tcp_receiver, args=(request.sid,))
        tcp_thread.daemon = True
        tcp_thread.start()
        
        emit('tcp_connected', {'host': host, 'port': port})
        
    except Exception as e:
        print(f"TCP connection failed for {request.sid}: {e}")
        emit('tcp_connection_failed', {'error': str(e)})

@socketio.on('tcp_send')
def on_tcp_send(data):
    """Send message to TCP server"""
    if request.sid not in websocket_to_tcp_bridge:
        emit('tcp_error', {'error': 'Not connected to TCP server'})
        return
    
    try:
        tcp_socket = websocket_to_tcp_bridge[request.sid]
        message = data.get('message')
        
        # Convert JSON message to pipe format for TCP server
        pipe_message = convert_json_to_pipe(message)
        
        tcp_socket.send(pipe_message.encode() + b'\n')
        
    except Exception as e:
        print(f"TCP send error for {request.sid}: {e}")
        emit('tcp_error', {'error': str(e)})

def convert_pipe_to_json(pipe_message):
    """Convert pipe format message to JSON"""
    parts = pipe_message.split('|')
    if not parts:
        return {"type": "unknown", "message": pipe_message}
    
    # Handle special internal messages
    if pipe_message.strip() == "PLAY_FIRST":
        print(f"Converting PLAY_FIRST trigger: {pipe_message}")
        return {"type": "play_first_trigger", "message": "P1 should play first move now"}
    
    try:
        code = int(parts[0])
    except ValueError:
        return {"type": "unknown", "message": pipe_message}
    
    if code == -1:  # OK or role assignment
        if len(parts) > 1:
            print(f"Converting role assignment message: {pipe_message}")
            return {"type": "role_assigned", "role": parts[1]}
        else:
            print(f"Converting OK message: {pipe_message}")
            return {"type": "ok", "message": "OK"}
    elif code == 1:  # Move
        if len(parts) == 3:
            # Include move data in JSON response for client synchronization
            return {
                "type": "opponent_move",
                "move": parts[1],
                "player": parts[2]
            }
    elif code == 2:  # Game end
        winner = parts[1] if len(parts) > 1 else "NONE"
        return {"type": "game_over", "winner": winner}
    elif code == -2:
        return {"type": "internal_error", "message": "Server internal error"}
    elif code == -3:
        return {"type": "illegal_move", "message": "Illegal move"}
    elif code == -5:
        return {"type": "message_misunderstood", "message": "Message misunderstood"}
    elif code == -6:
        return {"type": "move_lost", "message": "Move lost"}
    elif code == -7:
        return {"type": "game_aborted", "message": "Game aborted"}
    
    return {"type": "unknown", "message": pipe_message}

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
    """Handle individual client connection for network games"""
    global client_connections
    
    try:
        print(f"TCP Client connected from {addr}")
        client_connections.append(client_socket)
        
        # Send role assignment using protocol format
        role = "P1" if len(client_connections) == 1 else "P2"
        # Send -1 code for OK with role info (custom extension)
        role_message = f"-1|{role}"
        client_socket.send(role_message.encode() + b'\n')
        print(f"Assigned role {role} to client {addr}")
        
        # If this is the second player (P2), both players are now connected
        if len(client_connections) == 2:
            print("Both players connected - game can start")
            # Initialize network game instance
            if 'network_game' not in game_instances:
                game_instances['network_game'] = GameManager()
                print("Network game instance created")
        
        # Handle incoming messages
        while True:
            try:
                # Read until newline (protocol messages end with newline)
                message_data = b''
                while True:
                    chunk = client_socket.recv(1)
                    if not chunk:
                        return
                    if chunk == b'\n':
                        break
                    message_data += chunk
                
                if not message_data:
                    break
                
                message = message_data.decode().strip()
                print(f"Received from TCP {addr} ({role}): {message}")
                
                # Process message and send response
                response = process_protocol_message(message, role)
                if response:
                    # Check if it's a broadcast message (moves, NONE, game end)
                    if response.startswith("1|") or response.startswith("2|"):
                        # For moves and game events, broadcast to ALL clients (sender sees their move confirmed)
                        print(f"Broadcasting to all clients: {response}")
                        # Send to all clients including the sender for state synchronization
                        for client in client_connections[:]:
                            try:
                                client.send(response.encode() + b'\n')
                            except:
                                if client in client_connections:
                                    client_connections.remove(client)
                    else:
                        # For other responses (errors, confirmations), send back to sender only
                        print(f"Sending response to {addr}: {response}")
                        client_socket.send(response.encode() + b'\n')
                
            except Exception as e:
                print(f"Error handling TCP client {addr}: {e}")
                break
                
    except Exception as e:
        print(f"TCP Client connection error: {e}")
    finally:
        if client_socket in client_connections:
            client_connections.remove(client_socket)
        client_socket.close()
        print(f"TCP Client {addr} disconnected")
        
        # Clean up network game if no clients left
        if len(client_connections) == 0 and 'network_game' in game_instances:
            del game_instances['network_game']
            print("Network game instance removed - no clients connected")

def broadcast_to_tcp_clients(message, exclude_socket=None):
    """Broadcast message to all TCP clients except the sender"""
    if not message:
        return
        
    message_bytes = message.encode() + b'\n'
    
    for client_socket in client_connections[:]:  # Copy list to avoid modification during iteration
        if client_socket != exclude_socket:
            try:
                client_socket.send(message_bytes)
            except:
                # Remove dead connections
                if client_socket in client_connections:
                    client_connections.remove(client_socket)

def process_protocol_message(message, role):
    """Process network game messages using the specified protocol format"""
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
        
        print(f"Game initialized successfully for {role}")
        print("P2 has initialized the game. P1 should now play the first move.")
        
        # Find P1 client and trigger first move via a special internal message
        # We'll send a special message to P1 to indicate it should play first
        for i, client in enumerate(client_connections[:]):
            if i == 0:  # First connected client is P1
                try:
                    # Send a signal to P1 that it should play the first move
                    # We'll use a custom internal code for this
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
        
        if move_notation == "NONE":
            # Player skips turn - check if they actually can play
            game = game_instances.get('network_game')
            if game:
                from othello_engine import Player
                player_enum = Player.BLACK if player == 'B' else Player.WHITE
                valid_moves = game.board.get_valid_moves(player_enum)
                if valid_moves:
                    return "-3"  # Illegal move - can't skip when moves available
                else:
                    # Valid skip - switch to opponent and check if game is over
                    game.board.current_player = player_enum.opposite()
                    
                    # Check if opponent has moves
                    opponent_moves = game.board.get_valid_moves(game.board.current_player)
                    if not opponent_moves:
                        # Game over - neither player can move
                        print(f"Game over detected after {player} NONE")
                        winner = game.get_winner()
                        if winner:
                            winner_code = winner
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
        from othello_engine import Player
        player_enum = Player.BLACK if player == 'B' else Player.WHITE
        
        # Use GameManager's make_move with notation
        result = game.make_move(move_notation, player)
        
        if result['success']:
            # Broadcast move to all clients
            broadcast_message = f"1|{move_notation}|{player}"
            return broadcast_message
        else:
            return "-3"  # Illegal move
    
    elif code == 2:  # End of game
        if len(parts) != 2:
            return "-5"  # Incorrect format
        
        winner = parts[1].upper()
        if winner not in ['B', 'W', 'NONE']:
            return "-5"  # Incorrect format
        
        print(f"Game ended with winner: {winner}")
        # Simply acknowledge the game end - no more responses
        return "-1"
    
    elif code == 3:  # Resign
        # Player resigns - opponent wins
        opponent = 'W' if role == 'P1' else 'B'  # P1 is typically Black
        return f"2|{opponent}"
    
    elif code == 4:  # Timeout
        # Player claims timeout - they win
        winner = 'B' if role == 'P1' else 'W'  # P1 is typically Black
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
    """Start network game server"""
    global server_socket
    
    try:
        data = request.get_json()
        port = data.get('port', 4321)
        
        if server_socket:
            return jsonify({'success': False, 'error': 'Server already running'})
        
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind(('0.0.0.0', port))  # Accept connections from any IP
        server_socket.listen(5)  # Allow multiple connections
        
        def accept_connections():
            while server_socket:
                try:
                    client_socket, addr = server_socket.accept()
                    client_thread = threading.Thread(
                        target=handle_client_connection,
                        args=(client_socket, addr)
                    )
                    client_thread.daemon = True
                    client_thread.start()
                except Exception as e:
                    if server_socket:  # Only log if server is still supposed to be running
                        print(f"Server accept error: {e}")
                    break
        
        server_thread = threading.Thread(target=accept_connections)
        server_thread.daemon = True
        server_thread.start()
        
        local_ip = get_local_ip()
        print(f"TCP Server started on {local_ip}:{port}")
        
        return jsonify({
            'success': True, 
            'port': port, 
            'ip': local_ip,
            'message': f'TCP Server started on {local_ip}:{port}'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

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
    from othello_engine import OthelloBoard, Player as EnginePlayer
    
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
    from othello_engine import OthelloBoard, Player as EnginePlayer
    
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

if __name__ == '__main__':
    socketio.run(app, debug=True, host='0.0.0.0', port=4322)
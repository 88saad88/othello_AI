from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO, emit
import json
from audio import obtenir_coordonnees
from othello_tflite import OthelloTFLiteAI
import numpy as np

app = Flask(__name__, template_folder='templates', static_folder='static')
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app, cors_allowed_origins="*")  # Allow all origins for testing

# Game state - using a simple dictionary to map session IDs to game info/role
games = {}
# In a real application, you'd want a more robust game state management system

def parse_message(raw_message):
    """Parses a raw message string into a code and arguments."""
    if not isinstance(raw_message, str):
        return None, ['Invalid message format']
    parts = raw_message.strip().split('|')
    try:
        code = int(parts[0])
        args = parts[1:] if len(parts) > 1 else []
        # Ensure arguments are uppercase as per protocol
        args = [arg.upper() for arg in args]
        return code, args
    except (ValueError, IndexError):
        return None, ['Failed to parse message']

def format_message(code, *args):
    """Formats a code and arguments into a message string."""
    message = str(code)
    if args:
        # Ensure arguments are uppercase strings
        formatted_args = [str(arg).upper() for arg in args]
        message += '|' + '|'.join(formatted_args)
    return message

@app.route('/')
def index():
    return render_template('index.html')

@socketio.on('connect')
def handle_connect():
    print(f'Client connected: {request.sid}')
    # Assign player role based on number of connected clients
    connected_clients = list(games.keys())
    if len(connected_clients) < 2:
        role = 'P1' if len(connected_clients) == 0 else 'P2'
        games[request.sid] = {'role': role}
        emit('role_assigned', {'role': role}, room=request.sid)
        print(f'Assigned {role} to client {request.sid}')

        if len(games) == 2:
             print("Two players connected. Game can be initiated by P2.")
             # Optionally notify both players that the other has connected
             for sid, game_info in games.items():
                 emit('game_ready', {'message': 'Both players connected. P2 can initiate the game.'}, room=sid)

    else:
        print(f'Client {request.sid} connected, but game is full.')
        emit('error', {'message': 'Game is full.'}, room=request.sid)

@socketio.on('disconnect')
def handle_disconnect():
    print(f'Client disconnected: {request.sid}')
    if request.sid in games:
        del games[request.sid]
        # Notify remaining client that opponent disconnected
        for sid in games.keys():
            emit('opponent_disconnected', {'message': 'Your opponent disconnected. Game aborted.'}, room=sid)
        games.clear() # Clear game state if one player leaves

@socketio.on('message')
def handle_message(raw_message):
    print(f'Received raw message from {request.sid}: {raw_message}')
    code, args = parse_message(raw_message)

    if code is None:
        print(f'Failed to parse message from {request.sid}: {raw_message}')
        emit('message', format_message(-5), room=request.sid) # Send -5 error
        return

    print(f'Parsed message from {request.sid}: Code={code}, Args={args}')

    # Get player role
    player_role = games.get(request.sid, {}).get('role')
    if not player_role:
        print(f'Could not get role for client {request.sid}')
        emit('message', format_message(-2), room=request.sid) # Internal error
        return

    # --- Handle protocol codes ---
    if code == 0:
        # Code 0: Initialize the game (Expected from P2)
        if player_role == 'P2' and len(games) == 2:
            print('Game initiated by P2.')
            # P1 receives code 0 and should respond with their first move
            # P2 receives code 0 back (optional acknowledgment, not in protocol) or nothing
            # Let's emit 0 to P1 only to signal game start
            for sid, game_info in games.items():
                if game_info['role'] == 'P1':
                    emit('message', format_message(0), room=sid)
            # Server doesn't need a specific state for initialized, relies on moves

        else:
            print(f'Invalid Code 0 received from {player_role} (expected P2 or game not full).')
            emit('message', format_message(-5), room=request.sid) # Message misunderstood

    elif code == 1:
        # Code 1: Play a move (Expected from current player)
        if len(args) == 2:
            move = args[0]
            player_color_protocol = args[1]

            # Basic validation (more robust validation needed based on game state)
            expected_player_role = 'P1' if player_color_protocol == 'B' else 'P2'
            # Need actual game state to check if it's the correct player's turn and if move is valid
            # This requires storing the game board state on the server

            # For now, just broadcast the move and send OK
            other_player_sid = None
            for sid, game_info in games.items():
                if sid != request.sid:
                    other_player_sid = sid
                    break

            if other_player_sid:
                emit('message', format_message(1, move, player_color_protocol), room=other_player_sid)
                emit('message', format_message(-1), room=request.sid) # Send OK to sender
            else:
                print(f'Could not find opponent for client {request.sid}')
                emit('message', format_message(-2), room=request.sid) # Internal error

        else:
            print(f'Malformed Code 1 message from {request.sid}: {raw_message}')
            emit('message', format_message(-5), room=request.sid) # Message misunderstood

    elif code == 2:
        # Code 2: End of game (Expected from a player declaring win/draw)
        if len(args) == 1:
            winner = args[0]
            if winner in ['B', 'W', 'NONE']:
                print(f'Game end declared by {player_role}. Winner: {winner}')
                # Broadcast game end to the other player
                other_player_sid = None
                for sid, game_info in games.items():
                    if sid != request.sid:
                        other_player_sid = sid
                        break

                if other_player_sid:
                     emit('message', format_message(2, winner), room=other_player_sid)
                     emit('message', format_message(-1), room=request.sid) # Send OK to sender
                else:
                    print(f'Could not find opponent for client {request.sid}')
                    emit('message', format_message(-2), room=request.sid) # Internal error

            else:
                print(f'Malformed Code 2 winner arg from {request.sid}: {winner}')
                emit('message', format_message(-5), room=request.sid) # Message misunderstood

        else:
            print(f'Malformed Code 2 message from {request.sid}: {raw_message}')
            emit('message', format_message(-5), room=request.sid) # Message misunderstood

    elif code == 3:
        # Code 3: Resign (Expected from a player resigning)
        print(f'Resign received from {player_role}')
        # Determine winner and send Code 2 to opponent
        winner = 'W' if player_role == 'P1' else 'B'

        other_player_sid = None
        for sid, game_info in games.items():
            if sid != request.sid:
                other_player_sid = sid
                break

        if other_player_sid:
             emit('message', format_message(2, winner), room=other_player_sid)
             emit('message', format_message(-1), room=request.sid) # Send OK to sender of resign
        else:
            print(f'Could not find opponent for client {request.sid}')
            emit('message', format_message(-2), room=request.sid) # Internal error

    elif code == 4:
        # Code 4: Timeout (Expected from a player claiming timeout)
        print(f'Timeout claimed by {player_role}')
        # According to protocol, receiver of 4 sends -1, then sender of 4 declares winner (Code 2)
        # The logic for declaring winner after timeout needs to be handled on the client side
        # Server just acknowledges receipt of 4 and maybe informs the other player (optional)
        other_player_sid = None
        for sid, game_info in games.items():
            if sid != request.sid:
                other_player_sid = sid
                break

        if other_player_sid:
             # Optionally inform the other player of timeout claim
             # emit('message', format_message(4), room=other_player_sid) # Protocol doesn't explicitly state broadcasting 4
             pass # Just process on server side for now

        emit('message', format_message(-1), room=request.sid) # Send -1 OK to sender of 4

    # --- Handle negative response codes ---
    elif code == -1:
        # Code -1: OK
        print(f'Received OK (-1) from {player_role}')
        # Client-side logic will handle what receiving -1 means in context
        pass

    elif code == -2:
        # Code -2: Internal error
        print(f'Received Internal error (-2) from {player_role}')
        # Opponent reports internal error. Game should likely be aborted.
        # Server could force game end (Code 2 with ABORTED) or leave to clients.
        # Let clients handle based on receiving -2
        pass

    elif code == -3:
        # Code -3: Illegal move
        print(f'Received Illegal Move (-3) from {player_role}')
        # Opponent reports illegal move. Client needs to handle this.
        pass

    elif code == -5:
        # Code -5: Message misunderstood/incorrect format
        print(f'Received Message Misunderstood (-5) from {player_role}')
        # Opponent did not understand last message. Client might need to re-send or adjust.
        pass

    elif code == -6:
        # Code -6: Move lost
        print(f'Received Move Lost (-6) from {player_role} with args: {args}')
        # Opponent indicates move was lost. Client might need to re-send.
        pass

    elif code == -7:
        # Code -7: Game aborted
        print(f'Received Game Aborted (-7) from {player_role}')
        # Opponent has aborted the game. Clean up state.
        if request.sid in games:
             del games[request.sid]
        # Notify the other player if they are still connected
        for sid in games.keys():
             emit('message', format_message(-7), room=sid)
        games.clear()

    else:
        print(f'Received unknown code {code} from {request.sid}')
        emit('message', format_message(-5), room=request.sid) # Message misunderstood


@app.route('/api/voice', methods=['POST'])
def voice_recognition():
    try:
        row, col = obtenir_coordonnees()
        return jsonify({'status': 'success', 'row': row, 'col': col})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

ai = OthelloTFLiteAI("othello_model.tflite")

@app.route('/api/ia-move', methods=['POST'])
def ia_move():
    try:
        data = request.get_json()
        board = np.array(data['board'])
        color = data['color']  # 1 = noir, 2 = blanc

        # Vérifier que le plateau est valide
        if board.shape != (8, 8):
            return jsonify({'error': 'Invalid board shape'}), 400

        # One-hot encoding
        one_hot = np.zeros((8, 8, 3))
        one_hot[board == 0, 0] = 1  # Cases vides
        one_hot[board == 1, 1] = 1  # Pions noirs
        one_hot[board == 2, 2] = 1  # Pions blancs

        # Obtenir les prédictions de l'IA
        policy = ai.predict(one_hot)
        
        # Convertir les prédictions en coups valides
        valid_moves = []
        for i in range(8):
            for j in range(8):
                if board[i][j] == 0:  # Case vide
                    # Vérifier si le coup est valide
                    is_valid = False
                    for dx, dy in [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]:
                        x, y = i + dx, j + dy
                        if 0 <= x < 8 and 0 <= y < 8 and board[x][y] == (3 - color):  # Pion adverse
                            while 0 <= x < 8 and 0 <= y < 8:
                                if board[x][y] == 0:
                                    break
                                if board[x][y] == color:
                                    is_valid = True
                                    break
                                x += dx
                                y += dy
                        if is_valid:
                            break
                    if is_valid:
                        valid_moves.append((i, j, policy[i*8 + j]))

        if not valid_moves:
            return jsonify({'error': 'No valid moves available'}), 400

        # Choisir le meilleur coup valide
        best_move = max(valid_moves, key=lambda x: x[2])
        row, col = best_move[0], best_move[1]

        return jsonify({'row': row, 'col': col})

    except Exception as e:
        print(f"Error in AI move: {str(e)}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    socketio.run(app, debug=True, port=4321, host='0.0.0.0')
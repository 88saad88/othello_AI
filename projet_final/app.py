from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO, emit
import json
from audio import obtenir_coordonnees
import numpy as np
import time

app = Flask(__name__, template_folder='templates', static_folder='static')
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app, cors_allowed_origins="*")  # Allow all origins for testing

# Game state - using a simple dictionary to map session IDs to game info/role
games = {}
MAX_PLAYERS = 2

# Temporarily store player preferences (isServer) before role assignment
# player_preferences = {}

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
        formatted_args = []
        for arg in args:
            # NE PAS uppercaser si c'est du JSON (on détecte un tableau ou un objet)
            if isinstance(arg, str) and (arg.startswith('[') or arg.startswith('{')):
                formatted_args.append(arg)
            else:
                formatted_args.append(str(arg).upper())
        message += '|' + '|'.join(formatted_args)
    return message

@app.route('/')
def index():
    return render_template('index.html')

@socketio.on('connect')
def handle_connect():
    print(f'Client connected: {request.sid}')
    
    # Si le jeu est plein, remplacer le joueur le plus ancien
    if len(games) >= MAX_PLAYERS:
        # Trouver le joueur le plus ancien
        oldest_player = min(games.items(), key=lambda x: x[1]['connected_at'])[0]
        old_role = games[oldest_player]['role']
        
        # Déconnecter l'ancien joueur
        emit('error', {'message': f'You have been replaced by a new player. You were {old_role}.'}, room=oldest_player)
        del games[oldest_player]
        print(f'Replaced oldest player {oldest_player} (was {old_role})')
    
    # Attribuer un rôle au nouveau joueur basé sur l'ordre de connexion
    role = 'P1' if len(games) == 0 else 'P2'
    if role == 'P1':
        games[request.sid] = {
            'role': role,
            'connected_at': time.time(),
            'board': initial_board(),
            'current_player': 'black'
        }
    else:
        games[request.sid] = {
            'role': role,
            'connected_at': time.time(),
            'board': None,
            'current_player': None
        }
    emit('role_assigned', {'role': role}, room=request.sid)
    print(f'Assigned {role} to client {request.sid}')

    # Si deux joueurs sont connectés, notifier les deux avec leurs rôles
    if len(games) == 2:
        print("Two players connected. Game can be initiated by P2.")
        p1_sid = [sid for sid, g in games.items() if g['role'] == 'P1'][0]
        p2_sid = [sid for sid, g in games.items() if g['role'] == 'P2'][0]
        games[p2_sid]['board'] = [row[:] for row in games[p1_sid]['board']]
        games[p2_sid]['current_player'] = games[p1_sid]['current_player']
        # Notify P1 (Black) - waits for P2
        emit('game_ready', {
            'message': f'Both players connected. You are P1 (Black). Waiting for P2 to initiate.',
            'role': 'P1'
        }, room=p1_sid)
        
        # Notify P2 (White) - can initiate
        emit('game_ready', {
            'message': f'Both players connected. You are P2 (White). You can initiate the game.',
            'role': 'P2'
        }, room=p2_sid)

@socketio.on('disconnect')
def handle_disconnect():
    print(f'Client disconnected: {request.sid}')
    
    # Si le joueur était dans une partie
    if request.sid in games:
        role = games[request.sid]['role']
        del games[request.sid]
        # Notifier l'autre joueur avec le rôle du joueur déconnecté
        for sid in games.keys():
            emit('opponent_disconnected', {
                'message': f'Your opponent ({role}) disconnected. Game aborted.',
                'disconnected_role': role
            }, room=sid)
        # Clear games dictionary if a player disconnects from a 2-player game
        if len(games) < MAX_PLAYERS:
             games.clear()

    # Remove client from player_preferences - No longer needed, removing this part
    # if request.sid in player_preferences:
    #     del player_preferences[request.sid]
    
    print(f'Cleaned up state for client {request.sid}')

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
            # P1 reçoit code 0 et doit répondre avec son premier coup
            # Trouver le sid de P1
            p1_sid = None
            for sid, game_info in games.items():
                if game_info['role'] == 'P1':
                    p1_sid = sid
                    break
            if p1_sid:
                # Appliquer le premier coup noir (IA ou joueur)
                board = games[p1_sid]['board']
                current_player = games[p1_sid]['current_player']
                # Chercher un coup valide pour noir
                move_found = False
                for row in range(8):
                    for col in range(8):
                        if is_valid_move(board, row, col, 'black'):
                            flips = get_flips(board, row, col, 'black')
                            board[row][col] = 'black'
                            for fx, fy in flips:
                                board[fx][fy] = 'black'
                            move_str = chr(65 + col) + str(row + 1)
                            # Mettre à jour le joueur courant
                            next_player = get_opponent('black')
                            games[p1_sid]['current_player'] = next_player
                            # Mettre à jour aussi pour P2
                            for sid2, game_info2 in games.items():
                                games[sid2]['board'] = [r[:] for r in board]
                                games[sid2]['current_player'] = next_player
                            # Envoyer le coup à P2
                            for sid2, game_info2 in games.items():
                                if game_info2['role'] == 'P2':
                                    emit('message', format_message(1, move_str, 'B', json.dumps(board)), room=sid2)
                            move_found = True
                            break
                    if move_found:
                        break
                # Envoyer code 0 à P1 pour signaler le début (optionnel)
                emit('message', format_message(0), room=p1_sid)
            else:
                print('No P1 found for game init!')
        else:
            print(f'Invalid Code 0 received from {player_role} (expected P2 or game not full).')
            emit('message', format_message(-5), room=request.sid) # Message misunderstood

    elif code == 1:
        if len(args) == 2:
            move = args[0]
            player_color_protocol = args[1]
            expected_player_role = 'P1' if player_color_protocol == 'B' else 'P2'
            color = 'black' if player_color_protocol == 'B' else 'white'

            # Trouver l'autre joueur
            other_player_sid = None
            for sid, game_info in games.items():
                if sid != request.sid:
                    other_player_sid = sid
                    break

            # Récupérer le plateau et le joueur courant
            board = games[request.sid]['board']
            current_player = games[request.sid]['current_player']

            # Convertir le coup
            col = ord(move[0]) - 65
            row = int(move[1:]) - 1

            # Validation stricte du tour
            if color != current_player:
                print(f"Not {color}'s turn!")
                emit('message', format_message(-3), room=request.sid)
                return

            # Vérifier la validité du coup Othello
            if not is_valid_move(board, row, col, color):
                print(f"Invalid move: not a valid Othello move")
                emit('message', format_message(-3), room=request.sid)
                return

            # Appliquer le coup et les flips
            flips = get_flips(board, row, col, color)
            board[row][col] = color
            for fx, fy in flips:
                board[fx][fy] = color

            # Mettre à jour le joueur courant
            next_player = get_opponent(color)
            games[request.sid]['current_player'] = next_player
            if other_player_sid:
                games[other_player_sid]['board'] = [row[:] for row in board]
                games[other_player_sid]['current_player'] = next_player

            # Relayer le coup à l'autre joueur avec l'état du plateau
            if other_player_sid:
                emit('message', format_message(1, move, player_color_protocol, json.dumps(board)), room=other_player_sid)
                emit('message', format_message(-1), room=request.sid)
            else:
                emit('message', format_message(-2), room=request.sid)
        else:
            emit('message', format_message(-5), room=request.sid)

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

def initial_board():
    board = [[None for _ in range(8)] for _ in range(8)]
    board[3][3] = 'white'
    board[3][4] = 'black'
    board[4][3] = 'black'
    board[4][4] = 'white'
    return board

def get_opponent(color):
    return 'white' if color == 'black' else 'black'

def is_valid_move(board, row, col, color):
    if board[row][col] is not None:
        return False
    directions = [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]
    opponent = get_opponent(color)
    for dx, dy in directions:
        x, y = row + dx, col + dy
        found_opponent = False
        while 0 <= x < 8 and 0 <= y < 8:
            if board[x][y] is None:
                break
            if board[x][y] == color:
                if found_opponent:
                    return True
                break
            found_opponent = True
            x += dx
            y += dy
    return False

def get_flips(board, row, col, color):
    flips = []
    directions = [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]
    opponent = get_opponent(color)
    for dx, dy in directions:
        x, y = row + dx, col + dy
        temp = []
        while 0 <= x < 8 and 0 <= y < 8:
            if board[x][y] is None:
                break
            if board[x][y] == color:
                if temp:
                    flips.extend(temp)
                break
            temp.append((x, y))
            x += dx
            y += dy
    return flips

if __name__ == '__main__':
    socketio.run(app, debug=True, port=4321, host='0.0.0.0')
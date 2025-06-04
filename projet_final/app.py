from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO, emit
import json
from audio import obtenir_coordonnees
import numpy as np
import time
import argparse
import socketio as client_socketio
import threading
import socket
import random
import math

app = Flask(__name__, template_folder='templates', static_folder='static')
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app, cors_allowed_origins="*")  # Allow all origins for testing

# Game state - using a simple dictionary to map session IDs to game info/role
games = {}
MAX_PLAYERS = 2

# Temporarily store player preferences (isServer) before role assignment
# player_preferences = {}

class Game:
    def __init__(self):
        self.board = initial_board()
        self.current_player = 'black'
        self.last_move_time = time.time()
        self.error_count = {}  # Pour suivre les erreurs répétées
        self.move_timeout = 61  # 60 secondes + 1 seconde de marge comme spécifié
        self.last_error = None  # Pour détecter les erreurs répétées

    def check_timeout(self):
        """Vérifie si le joueur actuel a dépassé le temps imparti"""
        current_time = time.time()
        return (current_time - self.last_move_time) > self.move_timeout

    def record_error(self, error_type):
        """Enregistre une erreur et vérifie si elle est répétée"""
        if error_type == self.last_error:
            return True  # Erreur répétée détectée
        self.last_error = error_type
        return False

    def reset_timer(self):
        """Réinitialise le timer après un coup valide"""
        self.last_move_time = time.time()

def parse_message(raw_message):
    """Parses a raw message string into a code and arguments."""
    if not isinstance(raw_message, str):
        print("[ERROR] Invalid message format: not a string")
        return None, ['Invalid message format']
    parts = raw_message.strip().split('|')
    try:
        code = int(parts[0])
        args = parts[1:] if len(parts) > 1 else []
        # Ensure arguments are uppercase as per protocol
        args = [arg.upper() for arg in args]
        return code, args
    except (ValueError, IndexError):
        print(f"[ERROR] Failed to parse message: {raw_message}")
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
    print(f'[CONNECTION] New client connected: {request.sid}')
    
    # Si le jeu est plein, remplacer le joueur le plus ancien
    if len(games) >= MAX_PLAYERS:
        oldest_player = min(games.items(), key=lambda x: x[1]['connected_at'])[0]
        old_role = games[oldest_player]['role']
        print(f'[CONNECTION] Game full, replacing oldest player {oldest_player} (was {old_role})')
        
        emit('error', {'message': f'You have been replaced by a new player. You were {old_role}.'}, room=oldest_player)
        del games[oldest_player]
    
    # Attribuer un rôle au nouveau joueur
    role = 'P1' if len(games) == 0 else 'P2'
    print(f'[CONNECTION] Assigning role {role} to client {request.sid}')
    
    if role == 'P1':
        games[request.sid] = {
            'role': role,
            'connected_at': time.time(),
            'last_move_time': time.time(),
            'last_error': None,
            'board': initial_board(),
            'current_player': 'black'
        }
    else:
        games[request.sid] = {
            'role': role,
            'connected_at': time.time(),
            'last_move_time': time.time(),
            'last_error': None,
            'board': None,
            'current_player': None
        }
    emit('role_assigned', {'role': role}, room=request.sid)

    # Si deux joueurs sont connectés, notifier les deux
    if len(games) == 2:
        print("[GAME] Two players connected. Game can be initiated by P2.")
        p1_sid = [sid for sid, g in games.items() if g['role'] == 'P1'][0]
        p2_sid = [sid for sid, g in games.items() if g['role'] == 'P2'][0]
        games[p2_sid]['board'] = [row[:] for row in games[p1_sid]['board']]
        games[p2_sid]['current_player'] = games[p1_sid]['current_player']
        
        emit('game_ready', {
            'message': f'Both players connected. You are P1 (Black). Waiting for P2 to initiate.',
            'role': 'P1'
        }, room=p1_sid)
        
        emit('game_ready', {
            'message': f'Both players connected. You are P2 (White). You can initiate the game.',
            'role': 'P2'
        }, room=p2_sid)

@socketio.on('disconnect')
def handle_disconnect():
    print(f'[DISCONNECTION] Client disconnected: {request.sid}')
    
    if request.sid in games:
        role = games[request.sid]['role']
        print(f'[DISCONNECTION] Player {role} disconnected, cleaning up game state')
        del games[request.sid]
        
        for sid in games.keys():
            emit('opponent_disconnected', {
                'message': f'Your opponent ({role}) disconnected. Game aborted.',
                'disconnected_role': role
            }, room=sid)
        
        if len(games) < MAX_PLAYERS:
            print("[DISCONNECTION] Less than 2 players, clearing game state")
            games.clear()

    # Remove client from player_preferences - No longer needed, removing this part
    # if request.sid in player_preferences:
    #     del player_preferences[request.sid]
    
    print(f'[DISCONNECTION] Cleaned up state for client {request.sid}')

@socketio.on('message')
def handle_message(raw_message):
    current_time = time.time()
    print(f'[MESSAGE] Received from {request.sid}: {raw_message} at {current_time}')
    code, args = parse_message(raw_message)

    if code is None:
        print(f'[ERROR] Failed to parse message from {request.sid}: {raw_message}')
        emit('message', format_message(-5), room=request.sid)
        return

    # Vérification de la capitalisation
    if args:
        args = [arg.upper() if isinstance(arg, str) and not (arg.startswith('[') or arg.startswith('{')) else arg for arg in args]

    # Vérification du timeout avec logs détaillés
    if request.sid in games:
        game_info = games[request.sid]
        if 'last_move_time' in game_info:
            time_elapsed = current_time - game_info['last_move_time']
            print(f'[TIMEOUT_CHECK] Player {request.sid} - Time elapsed: {time_elapsed:.2f}s (limit: 61s)')
            
            if time_elapsed > 61:
                print(f'[TIMEOUT] Player {request.sid} exceeded time limit ({time_elapsed:.2f}s > 61s)')
                print(f'[TIMEOUT] Last move time: {game_info["last_move_time"]}, Current time: {current_time}')
                emit('message', format_message(4), room=request.sid)
                return
            else:
                print(f'[TIMEOUT_CHECK] Player {request.sid} within time limit')

    # Gestion des erreurs répétées avec logs détaillés
    if request.sid in games:
        game_info = games[request.sid]
        print(f'[ERROR_CHECK] Player {request.sid} - Current code: {code}, Last error: {game_info.get("last_error", "None")}')
        
        # CORRECTION: Ne considérer comme erreur répétée que les codes d'erreur négatifs SAUF -1 (OK)
        if code < 0 and code != -1 and 'last_error' in game_info and game_info['last_error'] == code:
            print(f'[ERROR] Repeated error detected for player {request.sid} - Error code: {code}')
            print(f'[ERROR] Sending Game Aborted (-7) to {request.sid}')
            emit('message', format_message(-7), room=request.sid)
            
            # Notifier l'autre joueur aussi
            for sid, info in games.items():
                if sid != request.sid:
                    print(f'[ERROR] Sending Game Aborted (-7) to opponent {sid}')
                    emit('message', format_message(-7), room=sid)
            return
        
        # Mettre à jour la dernière erreur seulement pour les codes d'erreur (SAUF -1)
        if code < 0 and code != -1:
            game_info['last_error'] = code
            print(f'[ERROR_CHECK] Updated last_error for {request.sid} to {code}')
        else:
            print(f'[ERROR_CHECK] Normal message code {code}, not updating last_error')

    # Mise à jour du timer après un coup valide avec logs
    if code == 1 and request.sid in games:
        old_time = games[request.sid]['last_move_time']
        games[request.sid]['last_move_time'] = current_time
        print(f'[TIMER_UPDATE] Player {request.sid} timer updated from {old_time} to {current_time}')

    player_role = games.get(request.sid, {}).get('role')
    if not player_role:
        print(f'[ERROR] Could not get role for client {request.sid}')
        emit('message', format_message(-2), room=request.sid)
        return

    print(f'[MESSAGE_PROCESSING] Player {request.sid} ({player_role}) sent code {code} with args {args}')

    # --- Handle protocol codes ---
    if code == 0:
        print(f'[CODE_0] Game initiation request from {player_role}')
        if player_role == 'P2' and len(games) == 2:
            print('[GAME] Game initiated by P2')
            p1_sid = None
            for sid, game_info in games.items():
                if game_info['role'] == 'P1':
                    p1_sid = sid
                    break
            
            if p1_sid:
                initial_board_state = initial_board()
                for sid, game_info in games.items():
                    games[sid]['board'] = [row[:] for row in initial_board_state]
                    games[sid]['current_player'] = 'black'
                    games[sid]['last_move_time'] = current_time  # Reset timer for both players
                
                print('[GAME] Game initialized. P1 (Black) to play first.')
                print(f'[GAME] Sending initiation message to P1: {p1_sid}')
                emit('message', format_message(0), room=p1_sid)
                print(f'[GAME] Sending OK (-1) to P2: {request.sid}')
                emit('message', format_message(-1), room=request.sid)
            else:
                print('[ERROR] No P1 found for game init!')
                emit('message', format_message(-2), room=request.sid)
        else:
            print(f'[ERROR] Invalid Code 0 received from {player_role} (len(games)={len(games)})')
            emit('message', format_message(-5), room=request.sid)

    elif code == 1:
        print(f'[CODE_1] Move request from {player_role} with args: {args}')
        if len(args) == 2:
            move = args[0]
            player_color_protocol = args[1]
            expected_player_role = 'P1' if player_color_protocol == 'B' else 'P2'
            color = 'black' if player_color_protocol == 'B' else 'white'

            print(f'[MOVE_VALIDATION] Move: {move}, Color: {color}, Expected role: {expected_player_role}, Actual role: {games[request.sid]["role"]}')

            if games[request.sid]['role'] != expected_player_role:
                print(f"[ERROR] Player role mismatch: {games[request.sid]['role']} tried to play as {expected_player_role}")
                emit('message', format_message(-3), room=request.sid)
                return

            other_player_sid = None
            for sid, game_info in games.items():
                if sid != request.sid:
                    other_player_sid = sid
                    break

            print(f'[MOVE_VALIDATION] Other player: {other_player_sid}')

            board = games[request.sid]['board']
            current_player = games[request.sid]['current_player']

            print(f'[MOVE_VALIDATION] Current player: {current_player}, Move color: {color}')

            if color != current_player:
                print(f"[ERROR] Not {color}'s turn! Current player is {current_player}")
                emit('message', format_message(-3), room=request.sid)
                return

            if move == 'NONE':
                print(f"[MOVE] Player {color} sent NONE - cannot play, passing turn")
                next_player = get_opponent(color)
                opponent_moves = []
                for row in range(8):
                    for col in range(8):
                        if is_valid_move(board, row, col, next_player):
                            opponent_moves.append((row, col))
                
                print(f'[MOVE] Opponent ({next_player}) has {len(opponent_moves)} valid moves')
                
                if len(opponent_moves) > 0:
                    games[request.sid]['current_player'] = next_player
                    games[request.sid]['last_move_time'] = current_time
                    if other_player_sid:
                        games[other_player_sid]['current_player'] = next_player
                        games[other_player_sid]['last_move_time'] = current_time
                    
                    print(f"[MOVE] Turn passed from {color} to {next_player}")
                    
                    if other_player_sid:
                        print(f'[MOVE] Sending NONE move to opponent {other_player_sid}')
                        emit('message', format_message(1, 'NONE', player_color_protocol, json.dumps(board)), room=other_player_sid)
                        print(f'[MOVE] Sending OK (-1) to current player {request.sid}')
                        emit('message', format_message(-1), room=request.sid)
                    else:
                        print('[ERROR] No opponent found for NONE move')
                        emit('message', format_message(-2), room=request.sid)
                else:
                    print(f"[GAME] Neither player can play after {color} sent NONE - game over")
                    black_count = sum(row.count('black') for row in board)
                    white_count = sum(row.count('white') for row in board)
                    
                    winner = 'B' if black_count > white_count else 'W' if white_count > black_count else 'NONE'
                    print(f"[GAME] Game over. Winner: {winner} (Black: {black_count}, White: {white_count})")
                    
                    emit('message', format_message(2, winner), room=request.sid)
                    if other_player_sid:
                        emit('message', format_message(2, winner), room=other_player_sid)
                return

            # Validation du coup normal
            col = ord(move[0]) - 65
            row = int(move[1:]) - 1

            print(f'[MOVE_VALIDATION] Move {move} -> row={row}, col={col}')

            if not is_valid_move(board, row, col, color):
                print(f"[ERROR] Invalid move: {move} not a valid Othello move for {color}")
                emit('message', format_message(-3), room=request.sid)
                return

            print(f"[MOVE] Valid move {move} by {color}")
            flips = get_flips(board, row, col, color)
            print(f"[MOVE] Move {move} will flip {len(flips)} pieces")
            
            board[row][col] = color
            for fx, fy in flips:
                board[fx][fy] = color

            next_player = get_opponent(color)
            games[request.sid]['current_player'] = next_player
            games[request.sid]['last_move_time'] = current_time
            
            if other_player_sid:
                games[other_player_sid]['board'] = [row[:] for row in board]
                games[other_player_sid]['current_player'] = next_player
                games[other_player_sid]['last_move_time'] = current_time

            print(f"[MOVE] Move {move} by {color} applied. Next player: {next_player}")

            if other_player_sid:
                print(f'[MOVE] Sending move to opponent {other_player_sid}')
                emit('message', format_message(1, move, player_color_protocol, json.dumps(board)), room=other_player_sid)
                print(f'[MOVE] Sending OK (-1) to current player {request.sid}')
                emit('message', format_message(-1), room=request.sid)
            else:
                print('[ERROR] No opponent found for move')
                emit('message', format_message(-2), room=request.sid)

            # Vérification de fin de partie
            next_player_moves = []
            for r in range(8):
                for c in range(8):
                    if is_valid_move(board, r, c, next_player):
                        next_player_moves.append((r, c))
            
            current_player_moves = []
            for r in range(8):
                for c in range(8):
                    if is_valid_move(board, r, c, color):
                        current_player_moves.append((r, c))
            
            print(f'[GAME_CHECK] Next player ({next_player}) has {len(next_player_moves)} moves')
            print(f'[GAME_CHECK] Current player ({color}) has {len(current_player_moves)} moves')
            
            board_full = all(board[r][c] is not None for r in range(8) for c in range(8))
            game_over = board_full or (len(next_player_moves) == 0 and len(current_player_moves) == 0)
            
            print(f'[GAME_CHECK] Board full: {board_full}, Game over: {game_over}')
            
            if game_over:
                print(f"[GAME] Game over detected after move {move}")
                black_count = sum(row.count('black') for row in board)
                white_count = sum(row.count('white') for row in board)
                
                winner = 'B' if black_count > white_count else 'W' if white_count > black_count else 'NONE'
                print(f"[GAME] Game over. Winner: {winner} (Black: {black_count}, White: {white_count})")
                
                emit('message', format_message(2, winner), room=request.sid)
                if other_player_sid:
                    emit('message', format_message(2, winner), room=other_player_sid)
                return
        else:
            print(f"[ERROR] Invalid move message format from {request.sid} - args: {args}")
            emit('message', format_message(-5), room=request.sid)

    elif code == 2:
        print(f'[CODE_2] Game end message from {player_role} with args: {args}')
        if len(args) == 1:
            winner = args[0]
            if winner in ['B', 'W', 'NONE']:
                print(f"[GAME] Game end confirmed. Winner: {winner}")
                # Retransmettre à l'autre joueur
                for sid, game_info in games.items():
                    if sid != request.sid:
                        print(f'[GAME] Forwarding game end to {sid}')
                        emit('message', format_message(2, winner), room=sid)
                print(f'[GAME] Sending OK (-1) to {request.sid}')
                emit('message', format_message(-1), room=request.sid)
            else:
                print(f"[ERROR] Invalid winner format: {winner}")
                emit('message', format_message(-5), room=request.sid)
        else:
            print(f"[ERROR] Invalid game end message format from {request.sid}")
            emit('message', format_message(-5), room=request.sid)

    elif code == 3:
        print(f'[CODE_3] Resign message from {player_role}')
        # Gestion de la démission
        for sid, game_info in games.items():
            if sid != request.sid:
                print(f'[RESIGN] Forwarding resign to {sid}')
                emit('message', format_message(3), room=sid)
        print(f'[RESIGN] Sending OK (-1) to {request.sid}')
        emit('message', format_message(-1), room=request.sid)

    elif code == 4:
        print(f'[CODE_4] Timeout claim from {player_role}')
        # Gestion de la réclamation de timeout
        for sid, game_info in games.items():
            if sid != request.sid:
                print(f'[TIMEOUT_CLAIM] Forwarding timeout claim to {sid}')
                emit('message', format_message(4), room=sid)
        print(f'[TIMEOUT_CLAIM] Sending OK (-1) to {request.sid}')
        emit('message', format_message(-1), room=request.sid)

    elif code == -1:
        print(f'[CODE_-1] OK acknowledgment from {player_role}')
        # C'est un acquittement, on ne fait rien de spécial
        pass

    else:
        print(f'[ERROR] Unknown message code {code} from {request.sid}')
        emit('message', format_message(-5), room=request.sid)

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

@app.route('/get_server_config')
def get_server_config():
    return jsonify({
        'server_ip': app.config.get('SERVER_IP'),
        'server_port': app.config.get('GAME_SERVER_PORT', 4321),
        'is_server': app.config.get('IS_SERVER'),
        'ai_vs_ai': app.config.get('AI_VS_AI'),
        'force_server_ip': app.config.get('FORCE_SERVER_IP')
    })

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

class ConsoleClient:
    def __init__(self, server_ip, server_port):
        self.server_ip = server_ip
        self.server_port = server_port
        self.sio = client_socketio.Client()
        self.role = None
        self.board = None
        self.current_player = None
        self.my_turn = False
        self.game_active = False
        
        # Gestionnaires d'événements
        self.setup_handlers()
    
    def setup_handlers(self):
        @self.sio.event
        def connect():
            print(f"[CONNEXION] Connecté au serveur {self.server_ip}:{self.server_port}")
        
        @self.sio.event
        def disconnect():
            print("[CONNEXION] Déconnecté du serveur")
            self.game_active = False
        
        @self.sio.event
        def role_assigned(data):
            self.role = data['role']
            role_name = "Noir (P1)" if self.role == 'P1' else "Blanc (P2)"
            print(f"[JEU] Rôle assigné : {role_name}")
            
        @self.sio.event
        def game_ready(data):
            print(f"[JEU] {data['message']}")
            if self.role == 'P2':
                print("[JEU] Vous pouvez initier la partie avec la commande 'init'")
                
        @self.sio.event
        def message(raw_message):
            self.handle_game_message(raw_message)
    
    def handle_game_message(self, raw_message):
        """Gère les messages du protocole de jeu"""
        print(f"[PROTOCOLE] Reçu: {raw_message}")
        
        parts = raw_message.split('|')
        try:
            code = int(parts[0])
            args = parts[1:] if len(parts) > 1 else []
        except:
            print("[ERREUR] Message invalide reçu")
            return
            
        if code == 0:  # Game initiated
            print("[JEU] Partie initiée ! À vous de jouer (Noir)")
            self.game_active = True
            self.my_turn = True
            self.current_player = 'black'
            self.board = initial_board()
            self.print_board()
            self.show_help()
            
        elif code == 1:  # Move received
            if len(args) >= 3:
                move = args[0]
                player = args[1]
                board_json = args[2]
                
                try:
                    self.board = json.loads(board_json)
                    player_name = "Noir" if player == 'B' else "Blanc"
                    print(f"[JEU] {player_name} a joué : {move}")
                    self.print_board()
                    
                    # C'est maintenant notre tour
                    self.my_turn = True
                    self.current_player = 'white' if player == 'B' else 'black'
                    print("[JEU] À votre tour !")
                    
                    # Envoyer OK
                    self.sio.emit('message', '-1')
                    
                except:
                    print("[ERREUR] Impossible de décoder le plateau")
                    
        elif code == 2:  # Game end
            if len(args) >= 1:
                winner = args[0]
                if winner == 'B':
                    print("[JEU] Fin de partie - Les noirs ont gagné !")
                elif winner == 'W':
                    print("[JEU] Fin de partie - Les blancs ont gagné !")
                else:
                    print("[JEU] Fin de partie - Match nul !")
                    
                self.game_active = False
                self.my_turn = False
                
                # Envoyer OK
                self.sio.emit('message', '-1')
                
        elif code == 3:  # Opponent resigned
            print("[JEU] Votre adversaire a abandonné - Vous avez gagné !")
            self.game_active = False
            self.my_turn = False
            # Envoyer OK
            self.sio.emit('message', '-1')
            
        elif code == -1:  # OK acknowledgment
            print("[PROTOCOLE] Message acquitté")
            
        elif code == -3:  # Illegal move
            print("[ERREUR] Coup illégal ! Essayez à nouveau.")
            
        elif code == -5:  # Message misunderstood
            print("[ERREUR] Message mal compris par le serveur")
            
        else:
            print(f"[PROTOCOLE] Code non géré : {code}")
    
    def print_board(self):
        """Affiche le plateau de jeu"""
        if not self.board:
            return
            
        print("\n   A B C D E F G H")
        for i, row in enumerate(self.board):
            line = f"{i+1}  "
            for cell in row:
                if cell == 'black':
                    line += "● "
                elif cell == 'white':
                    line += "○ "
                else:
                    line += ". "
            print(line)
        print()
        
        # Compter les pions
        black_count = sum(row.count('black') for row in self.board)
        white_count = sum(row.count('white') for row in self.board)
        print(f"Score - Noir: {black_count}, Blanc: {white_count}")
    
    def show_help(self):
        """Affiche l'aide"""
        print("\nCommandes disponibles :")
        print("- <coup> : Jouer un coup (ex: D3, E6)")
        print("- pass   : Passer son tour")
        print("- init   : Initier la partie (P2 seulement)")
        print("- board  : Afficher le plateau")
        print("- resign : Abandonner")
        print("- help   : Afficher cette aide")
        print("- quit   : Quitter")
    
    def connect_to_server(self):
        """Se connecter au serveur"""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                url = f"http://{self.server_ip}:{self.server_port}"
                print(f"[CONNEXION] Tentative de connexion {attempt + 1}/{max_retries} à {url}...")
                self.sio.connect(url, wait_timeout=10)
                
                # Attendre que la connexion soit stable
                time.sleep(1)
                
                if self.sio.connected:
                    print(f"[CONNEXION] Connexion réussie !")
                    return True
                else:
                    print(f"[CONNEXION] Connexion échouée (tentative {attempt + 1})")
                    
            except Exception as e:
                print(f"[CONNEXION ERREUR] Tentative {attempt + 1} échouée : {e}")
                if attempt < max_retries - 1:
                    print(f"[CONNEXION] Retry dans 2 secondes...")
                    time.sleep(2)
        
        print(f"[CONNEXION ERREUR] Impossible de se connecter après {max_retries} tentatives")
        return False
    
    def run(self):
        """Boucle principale du client console"""
        if not self.connect_to_server():
            return
            
        print("\n=== CLIENT CONSOLE OTHELLO ===")
        print("Tapez 'help' pour voir les commandes disponibles")
        
        while True:
            try:
                cmd = input("> ").strip().lower()
                
                if cmd == 'quit':
                    break
                elif cmd == 'help':
                    self.show_help()
                elif cmd == 'board':
                    self.print_board()
                elif cmd == 'init':
                    if self.role == 'P2':
                        print("[JEU] Initialisation de la partie...")
                        self.sio.emit('message', '0')
                    else:
                        print("[ERREUR] Seul P2 peut initier la partie")
                elif cmd == 'pass':
                    if self.my_turn and self.game_active:
                        my_color = 'B' if self.role == 'P1' else 'W'
                        self.sio.emit('message', f'1|NONE|{my_color}')
                        self.my_turn = False
                        print("[JEU] Tour passé")
                    else:
                        print("[ERREUR] Ce n'est pas votre tour ou la partie n'est pas active")
                elif cmd == 'resign':
                    if self.game_active:
                        print("[JEU] Abandon...")
                        self.sio.emit('message', '3')
                        self.game_active = False
                    else:
                        print("[ERREUR] Aucune partie active")
                elif len(cmd) >= 2 and cmd[0].isalpha() and cmd[1:].isdigit():
                    # Coup de jeu (ex: d3, e6)
                    if self.my_turn and self.game_active:
                        move = cmd.upper()
                        my_color = 'B' if self.role == 'P1' else 'W'
                        print(f"[JEU] Tentative de coup : {move}")
                        self.sio.emit('message', f'1|{move}|{my_color}')
                        self.my_turn = False
                    else:
                        print("[ERREUR] Ce n'est pas votre tour ou la partie n'est pas active")
                else:
                    print("[ERREUR] Commande inconnue. Tapez 'help' pour l'aide")
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"[ERREUR] Erreur de saisie : {e}")
        
        print("\n[DÉCONNEXION] Fermeture du client...")
        self.sio.disconnect()

def run_console_client(server_ip, server_port):
    """Lance le client console"""
    client = ConsoleClient(server_ip, server_port)
    client.run()

# AI Classes translated from JavaScript ai.js
class Zobrist:
    def __init__(self):
        # Pre-compute random numbers for better performance
        self.table = [[[random.randint(0, 0xFFFFFFFF) for _ in range(2)] for _ in range(8)] for _ in range(8)]
        # Cache for hash updates
        self.hash_cache = {}

    def hash_board(self, board):
        hash_value = 0
        for r in range(8):
            for c in range(8):
                if board[r][c] == 'black':
                    hash_value ^= self.table[r][c][0]
                elif board[r][c] == 'white':
                    hash_value ^= self.table[r][c][1]
        return hash_value & 0xFFFFFFFF

    def update_hash(self, hash_value, row, col, old_value, new_value):
        key = (hash_value, row, col, old_value, new_value)
        if key in self.hash_cache:
            return self.hash_cache[key]
        
        new_hash = hash_value
        if old_value == 'black':
            new_hash ^= self.table[row][col][0]
        elif old_value == 'white':
            new_hash ^= self.table[row][col][1]
        
        if new_value == 'black':
            new_hash ^= self.table[row][col][0]
        elif new_value == 'white':
            new_hash ^= self.table[row][col][1]
        
        self.hash_cache[key] = new_hash & 0xFFFFFFFF
        return new_hash & 0xFFFFFFFF

class TranspositionTable:
    def __init__(self):
        self.table = {}
        self.max_size = 1000000  # Limit table size to prevent memory issues

    def get(self, hash_value, depth, alpha, beta):
        entry = self.table.get(hash_value)
        if not entry or entry['depth'] < depth:
            return None

        if entry['flag'] == 'EXACT':
            return entry['score']
        if entry['flag'] == 'LOWERBOUND' and entry['score'] > alpha:
            alpha = entry['score']
        if entry['flag'] == 'UPPERBOUND' and entry['score'] < beta:
            beta = entry['score']

        if alpha >= beta:
            return entry['score']
        return None

    def set(self, hash_value, score, depth, flag):
        # Implement LRU-like behavior
        if len(self.table) >= self.max_size:
            # Remove oldest entry
            first_key = next(iter(self.table))
            del self.table[first_key]
        self.table[hash_value] = {'score': score, 'depth': depth, 'flag': flag}

class EnhancedAI:
    def __init__(self):
        # Strategic weights optimisés pour être plus agressif
        self.weights = {
            'corner': 120,    # Augmenté de 80 à 120
            'edge': 25,       # Augmenté de 15 à 25
            'mobility': 15,   # Augmenté de 8 à 15
            'stability': 20,  # Augmenté de 10 à 20
            'parity': 5,      # Augmenté de 3 à 5
            'potential_mobility': 10,  # Nouveau : mobilité potentielle
            'pattern': 30     # Nouveau : reconnaissance de motifs
        }
        
        # Livre d'ouvertures amélioré avec plus de variantes
        self.openings = {
            'initial': [(2, 3), (3, 2), (5, 4), (4, 5)],
            'corner_attack': [
                (0, 2), (2, 0), (5, 0), (7, 2),
                (0, 5), (2, 7), (5, 7), (7, 5)
            ],
            'edge_control': [
                (0, 3), (0, 4), (3, 0), (4, 0),
                (3, 7), (4, 7), (7, 3), (7, 4)
            ],
            'diagonal': [(1, 1), (1, 6), (6, 1), (6, 6)],  # Diagonales
            'center_expansion': [(2, 2), (2, 5), (5, 2), (5, 5)]  # Expansion centrale
        }
        
        # Motifs dangereux à éviter (positions qui donnent des coins à l'adversaire)
        self.dangerous_patterns = {
            (0, 0): [(0, 1), (1, 0), (1, 1)],  # Coin haut-gauche
            (0, 7): [(0, 6), (1, 7), (1, 6)],  # Coin haut-droite
            (7, 0): [(7, 1), (6, 0), (6, 1)],  # Coin bas-gauche
            (7, 7): [(7, 6), (6, 7), (6, 6)]   # Coin bas-droite
        }

    def is_opening(self, board):
        piece_count = sum(1 for row in board for cell in row if cell is not None)
        return piece_count <= 12  # Augmenté de 10 à 12

    def get_opening_move(self, board, color):
        valid_moves = self.get_valid_moves_for_board(board, color)
        if not valid_moves:
            return None

        # Prioriser les coins (valeur maximale)
        for move in valid_moves:
            if self.is_corner(move):
                return move

        # Éviter les motifs dangereux
        safe_moves = []
        for move in valid_moves:
            if not self.is_dangerous_pattern(move):
                safe_moves.append(move)
        
        if safe_moves:
            valid_moves = safe_moves

        # Ensuite les attaques de coins
        for move in valid_moves:
            if move in self.openings['corner_attack']:
                return move

        # Expansion centrale
        for move in valid_moves:
            if move in self.openings['center_expansion']:
                return move

        # Contrôle des bords
        for move in valid_moves:
            if move in self.openings['edge_control']:
                return move

        # Coups d'ouverture standards
        for move in valid_moves:
            if move in self.openings['initial']:
                return move

        # Diagonales
        for move in valid_moves:
            if move in self.openings['diagonal']:
                return move

        return valid_moves[0]
    
    def is_dangerous_pattern(self, move):
        """Vérifie si un coup donne accès à un coin à l'adversaire"""
        for corner, dangerous_moves in self.dangerous_patterns.items():
            if move in dangerous_moves:
                return True
        return False

    def is_corner(self, move):
        return (move[0] == 0 or move[0] == 7) and (move[1] == 0 or move[1] == 7)

    def is_edge(self, move):
        return move[0] == 0 or move[0] == 7 or move[1] == 0 or move[1] == 7

    def get_move(self, board, color):
        tt = TranspositionTable()
        zobrist = Zobrist()

        # Vérifier si on est en ouverture
        if self.is_opening(board):
            move = self.get_opening_move(board, color)
            if move:
                return move

        moves = self.get_valid_moves_for_board(board, color)
        if not moves:
            return None

        # Profondeur adaptative améliorée
        piece_count = sum(1 for row in board for cell in row if cell is not None)
        empty_count = 64 - piece_count
        mobility = len(moves)
        
        # Endgame parfait : recherche complète dans les 12 derniers coups
        if empty_count <= 12:
            max_depth = empty_count  # Recherche complète
        elif empty_count <= 20:
            max_depth = 8  # Augmenté de 6 à 8
        elif piece_count > 45:
            max_depth = 7  # Augmenté de 6 à 7
        elif mobility <= 5:
            max_depth = 6  # Augmenté de 5 à 6
        else:
            max_depth = 5  # Augmenté de 4 à 5

        # Tri des coups amélioré
        sorted_moves = self.sort_moves_advanced(moves, board, color)
        
        best_move = None
        best_score = float('-inf')

        for move in sorted_moves:
            new_board = self.make_move_on_board_cloned(board, move[0], move[1], color)
            hash_value = zobrist.hash_board(new_board)
            
            # Utilisation d'aspiration windows pour des recherches plus rapides
            if best_score == float('-inf'):
                score = -self.minimax_with_tt(new_board, max_depth - 1, float('-inf'), float('inf'), 
                                             self.get_opponent(color), tt, zobrist, hash_value)
            else:
                # Aspiration window
                alpha = best_score - 50
                beta = best_score + 50
                score = -self.minimax_with_tt(new_board, max_depth - 1, -beta, -alpha, 
                                             self.get_opponent(color), tt, zobrist, hash_value)
                # Si on sort de la fenêtre, recherche complète
                if score <= alpha or score >= beta:
                    score = -self.minimax_with_tt(new_board, max_depth - 1, float('-inf'), float('inf'), 
                                                 self.get_opponent(color), tt, zobrist, hash_value)

            if score > best_score:
                best_score = score
                best_move = move

        return best_move
    
    def sort_moves_advanced(self, moves, board, color):
        """Tri des coups amélioré avec plus de critères"""
        scored_moves = []
        for move in moves:
            score = 0
            row, col = move
            
            # Bonus corner (priorité maximale)
            if self.is_corner(move):
                score += 1000
            
            # Pénalité pour motifs dangereux
            elif self.is_dangerous_pattern(move):
                score -= 500
            
            # Bonus edge
            elif self.is_edge(move):
                score += 100
            
            # Bonus pour le nombre de pions retournés
            pieces_to_flip = self.get_pieces_to_flip_for_board(board, row, col, color)
            score += len(pieces_to_flip) * 10
            
            # Bonus pour la mobilité après le coup
            new_board = self.make_move_on_board_cloned(board, row, col, color)
            my_mobility = len(self.get_valid_moves_for_board(new_board, color))
            opponent_mobility = len(self.get_valid_moves_for_board(new_board, self.get_opponent(color)))
            score += (my_mobility - opponent_mobility) * 5
            
            # Bonus pour la stabilité (proximité des bords et coins)
            stability_score = self.evaluate_position_stability(row, col)
            score += stability_score
            
            scored_moves.append((move, score))
        
        scored_moves.sort(key=lambda x: x[1], reverse=True)
        return [move for move, score in scored_moves]
    
    def evaluate_position_stability(self, row, col):
        """Évalue la stabilité d'une position"""
        score = 0
        
        # Distance des bords (plus c'est proche, plus c'est stable)
        min_distance_to_edge = min(row, col, 7-row, 7-col)
        score += (4 - min_distance_to_edge) * 2
        
        # Bonus pour les positions centrales en début de partie
        if 2 <= row <= 5 and 2 <= col <= 5:
            score += 5
            
        return score

    def get_pieces_to_flip_for_board(self, board, row, col, player):
        pieces_to_flip = []
        directions = [
            (-1, -1), (-1, 0), (-1, 1),
            (0, -1),           (0, 1),
            (1, -1),  (1, 0),  (1, 1)
        ]
        for dx, dy in directions:
            x = row + dx
            y = col + dy
            temp_pieces = []
            found_opponent = False
            while 0 <= x < 8 and 0 <= y < 8:
                if board[x][y] is None:
                    break
                if board[x][y] == player:
                    if found_opponent:
                        pieces_to_flip.extend(temp_pieces)
                    break
                found_opponent = True
                temp_pieces.append((x, y))
                x += dx
                y += dy
        return pieces_to_flip

    def make_move_on_board_cloned(self, board, row, col, player):
        new_board = [row[:] for row in board]
        pieces_to_flip = self.get_pieces_to_flip_for_board(board, row, col, player)
        new_board[row][col] = player
        for r, c in pieces_to_flip:
            new_board[r][c] = player
        return new_board

    def quick_evaluate_move(self, move, board, player):
        score = 0
        row, col = move
        
        # Corner bonus (priorité absolue)
        if self.is_corner(move):
            score += 1000
        # Pénalité pour motifs dangereux
        elif self.is_dangerous_pattern(move):
            score -= 500
        # Edge bonus
        elif self.is_edge(move):
            score += 100
        
        # Mobility bonus (number of flips)
        pieces_to_flip = self.get_pieces_to_flip_for_board(board, row, col, player)
        score += len(pieces_to_flip) * 5
        
        return score

    def minimax_with_tt(self, board, depth, alpha, beta, player, tt, zobrist, hash_value):
        if depth == 0:
            return self.evaluate_board_advanced(board, player)

        cached = tt.get(hash_value, depth, alpha, beta)
        if cached is not None:
            return cached

        valid_moves = self.get_valid_moves_for_board(board, player)
        if not valid_moves:
            opp_moves = self.get_valid_moves_for_board(board, self.get_opponent(player))
            if not opp_moves:
                return self.evaluate_board_advanced(board, player)
            return -self.minimax_with_tt(board, depth - 1, -beta, -alpha, self.get_opponent(player), tt, zobrist, hash_value)

        # Sort moves for better alpha-beta pruning
        sorted_moves = self.sort_moves_advanced(valid_moves, board, player)
        
        value = float('-inf')
        flag = 'UPPERBOUND'

        for move in sorted_moves:
            new_board = self.make_move_on_board_cloned(board, move[0], move[1], player)
            new_hash = zobrist.update_hash(hash_value, move[0], move[1], None, player)
            score = -self.minimax_with_tt(new_board, depth - 1, -beta, -alpha, self.get_opponent(player), tt, zobrist, new_hash)

            value = max(value, score)
            if value > alpha:
                alpha = value
                flag = 'EXACT'
            if alpha >= beta:
                flag = 'LOWERBOUND'
                break

        tt.set(hash_value, value, depth, flag)
        return value

    def evaluate_board_advanced(self, board, player):
        weights = self.get_dynamic_weights(board)
        score = 0

        # Position evaluation with dynamic weights
        for r in range(8):
            for c in range(8):
                cell = board[r][c]
                if cell == player:
                    score += weights[r][c]
                elif cell == self.get_opponent(player):
                    score -= weights[r][c]

        # Strategic evaluations avec poids améliorés
        score += self.evaluate_corners(board, player) * self.weights['corner']
        score += self.evaluate_edges(board, player) * self.weights['edge']
        score += self.evaluate_mobility(board, player) * self.weights['mobility']
        score += self.evaluate_potential_mobility(board, player) * self.weights['potential_mobility']
        score += self.evaluate_stability(board, player) * self.weights['stability']
        score += self.evaluate_parity(board, player) * self.weights['parity']
        score += self.evaluate_patterns(board, player) * self.weights['pattern']

        return score
    
    def evaluate_potential_mobility(self, board, player):
        """Évalue la mobilité potentielle (cases vides adjacentes à nos pions)"""
        my_potential = 0
        opponent_potential = 0
        opponent = self.get_opponent(player)
        
        directions = [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]
        
        for r in range(8):
            for c in range(8):
                if board[r][c] is None:  # Case vide
                    adjacent_to_me = False
                    adjacent_to_opponent = False
                    
                    for dx, dy in directions:
                        nr, nc = r + dx, c + dy
                        if 0 <= nr < 8 and 0 <= nc < 8:
                            if board[nr][nc] == player:
                                adjacent_to_me = True
                            elif board[nr][nc] == opponent:
                                adjacent_to_opponent = True
                    
                    if adjacent_to_me:
                        my_potential += 1
                    if adjacent_to_opponent:
                        opponent_potential += 1
        
        return my_potential - opponent_potential
    
    def evaluate_patterns(self, board, player):
        """Évalue des motifs spécifiques"""
        score = 0
        opponent = self.get_opponent(player)
        
        # Pénalité pour donner accès aux coins
        for corner, dangerous_positions in self.dangerous_patterns.items():
            corner_r, corner_c = corner
            if board[corner_r][corner_c] is None:  # Coin libre
                for pos_r, pos_c in dangerous_positions:
                    if board[pos_r][pos_c] == player:
                        score -= 50  # Pénalité importante
                    elif board[pos_r][pos_c] == opponent:
                        score += 25  # Bonus si l'adversaire a cette position dangereuse
        
        # Bonus pour contrôler les lignes de coins
        corner_lines = [
            [(0, 0), (0, 1), (0, 2), (0, 3)],  # Ligne haut
            [(0, 0), (1, 0), (2, 0), (3, 0)],  # Ligne gauche
            # etc.
        ]
        
        for line in corner_lines:
            my_count = sum(1 for r, c in line if board[r][c] == player)
            opponent_count = sum(1 for r, c in line if board[r][c] == opponent)
            if my_count > opponent_count:
                score += my_count * 5
        
        return score

    def evaluate_corners(self, board, player):
        corners = [(0,0), (0,7), (7,0), (7,7)]
        score = 0
        
        for r, c in corners:
            if board[r][c] == player:
                score += 1
                # Bonus significatif pour contrôler les lignes adjacentes
                score += self.evaluate_corner_adjacent_edges(board, r, c, player) * 0.8  # Augmenté
            elif board[r][c] == self.get_opponent(player):
                score -= 1
        
        return score

    def evaluate_corner_adjacent_edges(self, board, corner_row, corner_col, player):
        score = 0
        opponent = self.get_opponent(player)
        
        # Check horizontal edge
        for c in range(1, 7):
            if corner_row == 0:
                if board[0][c] == player:
                    score += 1
                elif board[0][c] == opponent:
                    score -= 1
            else:
                if board[7][c] == player:
                    score += 1
                elif board[7][c] == opponent:
                    score -= 1
        
        # Check vertical edge
        for r in range(1, 7):
            if corner_col == 0:
                if board[r][0] == player:
                    score += 1
                elif board[r][0] == opponent:
                    score -= 1
            else:
                if board[r][7] == player:
                    score += 1
                elif board[r][7] == opponent:
                    score -= 1
        
        return score

    def evaluate_edges(self, board, player):
        score = 0
        opponent = self.get_opponent(player)
        
        # Bonus plus important pour les bords
        for i in range(1, 7):
            # Top edge
            if board[0][i] == player:
                score += 1.5  # Augmenté
            elif board[0][i] == opponent:
                score -= 1.5
            
            # Bottom edge
            if board[7][i] == player:
                score += 1.5
            elif board[7][i] == opponent:
                score -= 1.5
            
            # Left edge
            if board[i][0] == player:
                score += 1.5
            elif board[i][0] == opponent:
                score -= 1.5
            
            # Right edge
            if board[i][7] == player:
                score += 1.5
            elif board[i][7] == opponent:
                score -= 1.5
        
        return score

    def evaluate_mobility(self, board, player):
        my_moves = len(self.get_valid_moves_for_board(board, player))
        opp_moves = len(self.get_valid_moves_for_board(board, self.get_opponent(player)))
        
        # Bonus pour avoir plus de mobilité
        mobility_diff = my_moves - opp_moves
        
        # Pénalité plus forte pour les coups qui donnent des coins
        dangerous_penalty = self.count_dangerous_moves(board, player) * 3  # Augmenté
        
        return mobility_diff - dangerous_penalty

    def count_dangerous_moves(self, board, player):
        dangerous_count = 0
        moves = self.get_valid_moves_for_board(board, player)
        
        for move in moves:
            if self.is_dangerous_pattern(move):
                dangerous_count += 1
        
        return dangerous_count

    def evaluate_stability(self, board, player):
        stability = 0
        opponent = self.get_opponent(player)
        
        # Évaluation améliorée de la stabilité
        for r in range(8):
            for c in range(8):
                if board[r][c] == player:
                    stability_value = self.calculate_disc_stability(board, r, c, player)
                    stability += stability_value
                elif board[r][c] == opponent:
                    stability_value = self.calculate_disc_stability(board, r, c, opponent)
                    stability -= stability_value
        
        return stability
    
    def calculate_disc_stability(self, board, row, col, player):
        """Calcule la stabilité d'un pion spécifique"""
        # Coins = totalement stables
        if self.is_corner((row, col)):
            return 3
            
        # Bords = partiellement stables
        if self.is_edge((row, col)):
            return 2
            
        # Vérifier la stabilité directionnelle
        directions = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
        stable_directions = 0
        
        for dx, dy in directions:
            if self.is_stable_in_direction(board, row, col, dx, dy, player):
                stable_directions += 1
        
        return stable_directions / 8  # Normaliser entre 0 et 1
    
    def is_stable_in_direction(self, board, row, col, dx, dy, player):
        """Vérifie si un pion est stable dans une direction donnée"""
        # Vérifier dans une direction
        x, y = row + dx, col + dy
        while 0 <= x < 8 and 0 <= y < 8:
            if board[x][y] != player:
                return False
            x += dx
            y += dy
            
        # Vérifier dans la direction opposée
        x, y = row - dx, col - dy
        while 0 <= x < 8 and 0 <= y < 8:
            if board[x][y] != player:
                return False
            x -= dx
            y -= dy
            
        return True

    def evaluate_parity(self, board, player):
        total_discs = sum(1 for row in board for cell in row if cell is not None)
        my_discs = sum(1 for row in board for cell in row if cell == player)
        opp_discs = sum(1 for row in board for cell in row if cell == self.get_opponent(player))
        
        # En fin de partie, avoir plus de pions est mieux
        if total_discs > 50:
            return (my_discs - opp_discs) * 2  # Augmenté
        
        # En milieu de partie, avoir moins de pions peut être avantageux
        # mais on réduit cette pénalité
        return (opp_discs - my_discs) * 0.5  # Réduit

    def get_opponent(self, player):
        return 'white' if player == 'black' else 'black'

    def get_dynamic_weights(self, board):
        # Poids améliorés pour l'ouverture
        opening = [
            [120, -20, 20, 5, 5, 20, -20, 120],      # Coins plus importants
            [-20, -50, -5, -5, -5, -5, -50, -20],   # Positions dangereuses plus pénalisées
            [20, -5, 15, 3, 3, 15, -5, 20],
            [5, -5, 3, 3, 3, 3, -5, 5],
            [5, -5, 3, 3, 3, 3, -5, 5],
            [20, -5, 15, 3, 3, 15, -5, 20],
            [-20, -50, -5, -5, -5, -5, -50, -20],
            [120, -20, 20, 5, 5, 20, -20, 120]
        ]

        # Poids pour la fin de partie
        endgame = [
            [150, -25, 25, 10, 10, 25, -25, 150],    # Coins encore plus importants
            [-25, -60, -8, -8, -8, -8, -60, -25],
            [25, -8, 20, 5, 5, 20, -8, 25],
            [10, -8, 5, 5, 5, 5, -8, 10],
            [10, -8, 5, 5, 5, 5, -8, 10],
            [25, -8, 20, 5, 5, 20, -8, 25],
            [-25, -60, -8, -8, -8, -8, -60, -25],
            [150, -25, 25, 10, 10, 25, -25, 150]
        ]

        # Interpolation améliorée
        count = sum(1 for row in board for cell in row if cell is not None)
        alpha = max(0, min(1, (count - 20) / (58 - 20)))
        
        weights = []
        for r in range(8):
            weights.append([])
            for c in range(8):
                weights[r].append(opening[r][c] * (1 - alpha) + endgame[r][c] * alpha)
        return weights

    def get_valid_moves_for_board(self, board, player):
        moves = []
        for r in range(8):
            for c in range(8):
                if board[r][c] is None and len(self.get_pieces_to_flip_for_board(board, r, c, player)) > 0:
                    moves.append((r, c))
        return moves

class AIConsoleClient:
    """Client IA pour le mode console"""
    def __init__(self, server_ip, server_port):
        self.server_ip = server_ip
        self.server_port = server_port
        self.sio = client_socketio.Client()
        self.role = None
        self.board = None
        self.current_player = None
        self.my_turn = False
        self.game_active = False
        
        # Initialize the Enhanced AI
        self.ai = EnhancedAI()
        
        # Gestionnaires d'événements
        self.setup_handlers()
    
    def setup_handlers(self):
        @self.sio.event
        def connect():
            print(f"[IA] Connectée au serveur {self.server_ip}:{self.server_port}")
        
        @self.sio.event
        def disconnect():
            print("[IA] Déconnectée du serveur")
            self.game_active = False
        
        @self.sio.event
        def role_assigned(data):
            self.role = data['role']
            role_name = "Noir (P1)" if self.role == 'P1' else "Blanc (P2)"
            print(f"[IA] Rôle assigné : {role_name}")
            
        @self.sio.event
        def game_ready(data):
            print(f"[IA] {data['message']}")
            if self.role == 'P2':
                print("[IA] Initialisation de la partie dans 2 secondes...")
                # Délai pour s'assurer que la connexion est stable
                threading.Timer(2.0, self.initiate_game).start()
                
        @self.sio.event
        def message(raw_message):
            self.handle_game_message(raw_message)
    
    def handle_game_message(self, raw_message):
        """Gère les messages du protocole de jeu"""
        print(f"[IA PROTOCOLE] Reçu: {raw_message}")
        
        parts = raw_message.split('|')
        try:
            code = int(parts[0])
            args = parts[1:] if len(parts) > 1 else []
        except:
            print("[IA ERREUR] Message invalide reçu")
            return
            
        if code == 0:  # Game initiated
            print("[IA] Partie initiée ! IA Noir commence")
            self.game_active = True
            self.my_turn = True
            self.current_player = 'black'
            self.board = initial_board()
            self.print_board()
            # L'IA joue immédiatement
            self.make_ai_move()
            
        elif code == 1:  # Move received
            if len(args) >= 3:
                move = args[0]
                player = args[1]
                board_json = args[2]
                
                try:
                    self.board = json.loads(board_json)
                    player_name = "Noir" if player == 'B' else "Blanc"
                    print(f"[IA] {player_name} a joué : {move}")
                    self.print_board()
                    
                    # C'est maintenant notre tour
                    self.my_turn = True
                    self.game_active = True  # S'assurer que le jeu est actif
                    self.current_player = 'white' if player == 'B' else 'black'
                    
                    print(f"[IA DEBUG] game_active: {self.game_active}, my_turn: {self.my_turn}")
                    
                    # Envoyer OK
                    try:
                        self.sio.emit('message', '-1')
                    except Exception as e:
                        print(f"[IA ERREUR] Impossible d'envoyer OK : {e}")
                    
                    # L'IA joue après un délai
                    print("[IA] Planification du coup dans 1 seconde...")
                    threading.Timer(1.0, self.make_ai_move).start()
                    
                except:
                    print("[IA ERREUR] Impossible de décoder le plateau")
                    
        elif code == 2:  # Game end
            if len(args) >= 1:
                winner = args[0]
                if winner == 'B':
                    print("[IA] Fin de partie - Les noirs ont gagné !")
                elif winner == 'W':
                    print("[IA] Fin de partie - Les blancs ont gagné !")
                else:
                    print("[IA] Fin de partie - Match nul !")
                    
                self.game_active = False
                self.my_turn = False
                
                # Envoyer OK
                try:
                    self.sio.emit('message', '-1')
                except Exception as e:
                    print(f"[IA ERREUR] Impossible d'envoyer OK fin de partie : {e}")
                
        elif code == 3:  # Opponent resigned
            print("[IA] L'adversaire a abandonné - IA a gagné !")
            self.game_active = False
            self.my_turn = False
            try:
                self.sio.emit('message', '-1')
            except Exception as e:
                print(f"[IA ERREUR] Impossible d'envoyer OK abandon : {e}")
            
        elif code == -1:  # OK acknowledgment
            pass  # L'IA n'affiche pas les acquittements
            
        elif code == -3:  # Illegal move
            print("[IA ERREUR] Coup illégal ! Tentative d'un autre coup...")
            self.make_ai_move()
            
        else:
            print(f"[IA PROTOCOLE] Code non géré : {code}")
    
    def print_board(self):
        """Affiche le plateau de jeu"""
        if not self.board:
            return
            
        print("\n   A B C D E F G H")
        for i, row in enumerate(self.board):
            line = f"{i+1}  "
            for cell in row:
                if cell == 'black':
                    line += "● "
                elif cell == 'white':
                    line += "○ "
                else:
                    line += ". "
            print(line)
        print()
        
        # Compter les pions
        black_count = sum(row.count('black') for row in self.board)
        white_count = sum(row.count('white') for row in self.board)
        print(f"Score - Noir: {black_count}, Blanc: {white_count}")
    
    def initiate_game(self):
        """Initie la partie avec vérification de connexion"""
        if self.sio.connected and self.role == 'P2':
            print("[IA] Envoi de l'initialisation...")
            try:
                self.sio.emit('message', '0')
            except Exception as e:
                print(f"[IA ERREUR] Impossible d'envoyer l'initialisation : {e}")
                # Retry dans 1 seconde
                threading.Timer(1.0, self.initiate_game).start()
        else:
            print(f"[IA ERREUR] Connexion: {self.sio.connected}, Rôle: {self.role}")
    
    def make_ai_move(self):
        """L'IA fait un coup"""
        print(f"[IA DEBUG] make_ai_move appelé - my_turn: {self.my_turn}, game_active: {self.game_active}")
        
        if not self.my_turn or not self.game_active:
            print(f"[IA DEBUG] Sortie early - my_turn: {self.my_turn}, game_active: {self.game_active}")
            return
            
        if not self.sio.connected:
            print("[IA ERREUR] Connexion perdue, impossible de jouer")
            return
            
        my_color = 'black' if self.role == 'P1' else 'white'
        my_color_protocol = 'B' if self.role == 'P1' else 'W'
        
        print(f"[IA] Réflexion en cours ({my_color})...")
        
        try:
            # Use Enhanced AI to get the best move
            best_move = self.ai.get_move(self.board, my_color)
            
            if best_move:
                row, col = best_move
                move_notation = chr(65 + col) + str(row + 1)
                print(f"[IA] Coup choisi par l'IA avancée : {move_notation} (évaluation stratégique)")
                self.sio.emit('message', f'1|{move_notation}|{my_color_protocol}')
            else:
                # Pas de coup possible, passer
                print(f"[IA] Aucun coup possible, passage du tour")
                self.sio.emit('message', f'1|NONE|{my_color_protocol}')
        except Exception as e:
            print(f"[IA ERREUR] Erreur dans l'IA avancée : {e}")
            # Fallback to random move if AI fails
            valid_moves = []
            for row in range(8):
                for col in range(8):
                    if is_valid_move(self.board, row, col, my_color):
                        move_notation = chr(65 + col) + str(row + 1)
                        valid_moves.append(move_notation)
            
            if valid_moves:
                chosen_move = random.choice(valid_moves)
                print(f"[IA] Coup de secours aléatoire : {chosen_move}")
                self.sio.emit('message', f'1|{chosen_move}|{my_color_protocol}')
            else:
                print(f"[IA] Aucun coup possible, passage du tour")
                self.sio.emit('message', f'1|NONE|{my_color_protocol}')
        
        self.my_turn = False
    
    def connect_to_server(self):
        """Se connecter au serveur"""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                url = f"http://{self.server_ip}:{self.server_port}"
                print(f"[IA] Tentative de connexion {attempt + 1}/{max_retries} à {url}...")
                self.sio.connect(url, wait_timeout=10)
                
                # Attendre que la connexion soit stable
                time.sleep(1)
                
                if self.sio.connected:
                    print(f"[IA] Connexion réussie !")
                    return True
                else:
                    print(f"[IA] Connexion échouée (tentative {attempt + 1})")
                    
            except Exception as e:
                print(f"[IA ERREUR] Tentative {attempt + 1} échouée : {e}")
                if attempt < max_retries - 1:
                    print(f"[IA] Retry dans 2 secondes...")
                    time.sleep(2)
        
        print(f"[IA ERREUR] Impossible de se connecter après {max_retries} tentatives")
        return False
    
    def run(self):
        """Boucle principale de l'IA"""
        if not self.connect_to_server():
            return
            
        print("\n=== IA CONSOLE OTHELLO ===")
        print("L'IA joue automatiquement...")
        
        try:
            # Garder l'IA en vie
            while self.sio.connected:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n[IA] Arrêt de l'IA...")
        
        self.sio.disconnect()

class AIServerConsole:
    """Serveur avec IA intégrée"""
    def __init__(self, port):
        self.port = port
        self.server_thread = None
        self.ai_client = None
        
    def start_server(self):
        """Lance le serveur dans un thread séparé"""
        def run_server():
            socketio.run(app, host='0.0.0.0', port=self.port, debug=False)
        
        self.server_thread = threading.Thread(target=run_server, daemon=True)
        self.server_thread.start()
        
        # Attendre que le serveur soit prêt
        time.sleep(2)
    
    def start_ai_client(self):
        """Lance l'IA cliente qui se connecte au serveur local"""
        self.ai_client = AIConsoleClient('127.0.0.1', self.port)
        self.ai_client.run()
    
    def run(self):
        """Lance le serveur avec IA"""
        print("[SERVER AI] Démarrage du serveur...")
        self.start_server()
        
        print("[SERVER AI] Serveur démarré, lancement de l'IA Noir...")
        self.start_ai_client()

def run_ai_client_console(server_ip, server_port):
    """Lance le client IA console"""
    client = AIConsoleClient(server_ip, server_port)
    client.run()

def run_ai_server_console(port):
    """Lance le serveur avec IA intégrée"""
    server = AIServerConsole(port)
    server.run()

class RawSocketServer:
    """Serveur utilisant des sockets TCP bruts"""
    def __init__(self, port):
        self.port = port
        self.socket = None
        self.clients = {}
        self.game_state = {
            'board': initial_board(),
            'current_player': 'black',
            'players': {}
        }
        
    def start_server(self):
        """Démarre le serveur TCP"""
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.socket.bind(('0.0.0.0', self.port))
        self.socket.listen(2)
        print(f"[RAW SERVER] Serveur TCP démarré sur port {self.port}")
        print(f"[RAW SERVER] Attente des connexions clients...")
        
        while len(self.clients) < 2:
            try:
                client_sock, addr = self.socket.accept()
                print(f"[RAW SERVER] Nouvelle connexion : {addr}")
                
                # Assigner un rôle
                role = 'P1' if len(self.clients) == 0 else 'P2'
                self.clients[client_sock] = {
                    'role': role,
                    'addr': addr,
                    'connected_at': time.time()
                }
                
                print(f"[RAW SERVER] Client {addr} assigné au rôle {role}")
                
                # Démarrer un thread pour gérer ce client
                client_thread = threading.Thread(
                    target=self.handle_client, 
                    args=(client_sock,), 
                    daemon=True
                )
                client_thread.start()
                
                # Si 2 joueurs connectés, notifier
                if len(self.clients) == 2:
                    self.notify_game_ready()
                    
            except Exception as e:
                print(f"[RAW SERVER ERROR] Erreur d'acceptation : {e}")
                break
    
    def handle_client(self, client_sock):
        """Gère les messages d'un client"""
        try:
            while True:
                data = client_sock.recv(1024).decode('utf-8').strip()
                if not data:
                    break
                    
                print(f"[RAW SERVER] Reçu de {self.clients[client_sock]['addr']}: {data}")
                self.process_message(client_sock, data)
                
        except Exception as e:
            print(f"[RAW SERVER ERROR] Erreur client {self.clients[client_sock]['addr']}: {e}")
        finally:
            self.disconnect_client(client_sock)
    
    def process_message(self, client_sock, message):
        """Traite un message reçu d'un client"""
        parts = message.split('|')
        try:
            code = int(parts[0])
            args = parts[1:] if len(parts) > 1 else []
        except:
            self.send_to_client(client_sock, "-5")  # Message misunderstood
            return
            
        client_info = self.clients[client_sock]
        
        if code == 0:  # Game initiation
            if client_info['role'] == 'P2':
                print("[RAW SERVER] Partie initiée par P2")
                # Envoyer à P1
                p1_sock = self.get_client_by_role('P1')
                if p1_sock:
                    self.send_to_client(p1_sock, "0")
                self.send_to_client(client_sock, "-1")  # OK
            else:
                self.send_to_client(client_sock, "-5")  # Invalid
                
        elif code == 1:  # Move
            if len(args) >= 2:
                move = args[0]
                player_color = args[1]
                
                # Traiter le coup (version simplifiée)
                other_client = self.get_other_client(client_sock)
                if other_client:
                    # Transmettre le coup à l'autre joueur
                    board_json = json.dumps(self.game_state['board'])
                    message = f"1|{move}|{player_color}|{board_json}"
                    self.send_to_client(other_client, message)
                    
                self.send_to_client(client_sock, "-1")  # OK
            else:
                self.send_to_client(client_sock, "-5")  # Invalid format
                
        # Autres codes à implémenter selon les besoins...
    
    def send_to_client(self, client_sock, message):
        """Envoie un message à un client"""
        try:
            client_sock.send((message + '\n').encode('utf-8'))
            print(f"[RAW SERVER] Envoyé à {self.clients[client_sock]['addr']}: {message}")
        except Exception as e:
            print(f"[RAW SERVER ERROR] Impossible d'envoyer à {self.clients[client_sock]['addr']}: {e}")
    
    def get_client_by_role(self, role):
        """Trouve un client par son rôle"""
        for sock, info in self.clients.items():
            if info['role'] == role:
                return sock
        return None
    
    def get_other_client(self, client_sock):
        """Trouve l'autre client"""
        for sock in self.clients:
            if sock != client_sock:
                return sock
        return None
    
    def notify_game_ready(self):
        """Notifie que la partie peut commencer"""
        print("[RAW SERVER] Deux joueurs connectés - Partie prête")
        # Logique de notification si nécessaire
    
    def disconnect_client(self, client_sock):
        """Déconnecte un client"""
        if client_sock in self.clients:
            addr = self.clients[client_sock]['addr']
            print(f"[RAW SERVER] Client {addr} déconnecté")
            del self.clients[client_sock]
            client_sock.close()

class RawSocketClient:
    """Client utilisant des sockets TCP bruts"""
    def __init__(self, server_ip, server_port):
        self.server_ip = server_ip
        self.server_port = server_port
        self.socket = None
        self.connected = False
        
    def connect_to_server(self):
        """Se connecte au serveur TCP"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.server_ip, self.server_port))
            self.connected = True
            print(f"[RAW CLIENT] Connecté à {self.server_ip}:{self.server_port}")
            return True
        except Exception as e:
            print(f"[RAW CLIENT ERROR] Connexion échouée : {e}")
            return False
    
    def send_message(self, message):
        """Envoie un message au serveur"""
        if self.connected:
            try:
                self.socket.send((message + '\n').encode('utf-8'))
                print(f"[RAW CLIENT] Envoyé : {message}")
            except Exception as e:
                print(f"[RAW CLIENT ERROR] Envoi échoué : {e}")
                self.connected = False
    
    def receive_message(self):
        """Reçoit un message du serveur"""
        if self.connected:
            try:
                data = self.socket.recv(1024).decode('utf-8').strip()
                if data:
                    print(f"[RAW CLIENT] Reçu : {data}")
                    return data
            except Exception as e:
                print(f"[RAW CLIENT ERROR] Réception échouée : {e}")
                self.connected = False
        return None
    
    def run_interactive(self):
        """Mode interactif pour tester"""
        if not self.connect_to_server():
            return
            
        print("\n=== CLIENT RAW SOCKET OTHELLO ===")
        print("Commandes : 0 (init), 1|D3|B (move), quit")
        
        # Thread pour recevoir les messages
        def receive_loop():
            while self.connected:
                msg = self.receive_message()
                if not msg:
                    break
        
        recv_thread = threading.Thread(target=receive_loop, daemon=True)
        recv_thread.start()
        
        # Boucle interactive
        while self.connected:
            try:
                cmd = input("> ").strip()
                if cmd == 'quit':
                    break
                elif cmd:
                    self.send_message(cmd)
            except KeyboardInterrupt:
                break
        
        self.socket.close()
        print("[RAW CLIENT] Déconnexion")

def run_raw_socket_server(port):
    """Lance le serveur raw socket"""
    server = RawSocketServer(port)
    server.start_server()

def run_raw_socket_client(server_ip, server_port):
    """Lance le client raw socket"""
    client = RawSocketClient(server_ip, server_port)
    client.run_interactive()

class RawSocketAIClient:
    """Client IA utilisant des sockets TCP bruts"""
    def __init__(self, server_ip, server_port):
        self.server_ip = server_ip
        self.server_port = server_port
        self.socket = None
        self.connected = False
        self.role = None
        self.board = None
        self.current_player = None
        self.my_turn = False
        self.game_active = False
        
        # Initialize the Enhanced AI
        self.ai = EnhancedAI()
        
    def connect_to_server(self):
        """Se connecte au serveur TCP"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.server_ip, self.server_port))
            self.connected = True
            print(f"[RAW IA] Connecté à {self.server_ip}:{self.server_port}")
            return True
        except Exception as e:
            print(f"[RAW IA ERROR] Connexion échouée : {e}")
            return False
    
    def send_message(self, message):
        """Envoie un message au serveur"""
        if self.connected:
            try:
                # S'assurer qu'il n'y a qu'un seul \n à la fin
                clean_message = message.strip() + '\n'
                self.socket.send(clean_message.encode('utf-8'))
                print(f"[RAW IA] Envoyé : {message}")
            except Exception as e:
                print(f"[RAW IA ERROR] Envoi échoué : {e}")
                self.connected = False
    
    def receive_message(self):
        """Reçoit un message du serveur"""
        if self.connected:
            try:
                data = self.socket.recv(1024).decode('utf-8').strip()
                if data:
                    print(f"[RAW IA] Reçu : {data}")
                    return data
            except Exception as e:
                print(f"[RAW IA ERROR] Réception échouée : {e}")
                self.connected = False
        return None
    
    def handle_message(self, message):
        """Traite un message reçu"""
        # Nettoyer le message de tout caractère de fin de ligne
        clean_message = message.strip()
        parts = clean_message.split('|')
        try:
            code = int(parts[0])
            args = parts[1:] if len(parts) > 1 else []
        except:
            print(f"[RAW IA ERROR] Message invalide reçu : '{clean_message}'")
            return
            
        print(f"[RAW IA DEBUG] Message reçu - Code: {code}, Args: {args}, Nombre d'args: {len(args)}")
            
        if code == 0:  # Game initiated
            print("[RAW IA] Partie initiée ! IA commence")
            self.game_active = True
            self.my_turn = True
            self.current_player = 'black'
            self.board = initial_board()
            self.role = 'P1'  # Premier à jouer
            self.print_board()
            # L'IA joue immédiatement
            print("[RAW IA] Planification du premier coup...")
            threading.Timer(1.0, self.make_ai_move).start()
            
        elif code == 1:  # Move received
            print(f"[RAW IA DEBUG] Traitement du coup reçu - Args: {args}")
            
            if len(args) >= 2:  # Au minimum move et player
                move = args[0]
                player = args[1]
                
                # Si on a le board JSON en 3ème argument, l'utiliser
                if len(args) >= 3:
                    board_json = args[2]
                    try:
                        self.board = json.loads(board_json)
                        print(f"[RAW IA DEBUG] Board mis à jour depuis JSON")
                    except Exception as e:
                        print(f"[RAW IA ERROR] Impossible de décoder le plateau JSON : {e}")
                        # Continuer avec le board actuel
                else:
                    print(f"[RAW IA DEBUG] Pas de board JSON, application manuelle du coup")
                    # S'assurer qu'on a un board valide
                    if not self.board:
                        print(f"[RAW IA DEBUG] Initialisation d'un board par défaut")
                        self.board = initial_board()
                    
                    # Appliquer manuellement le coup reçu
                    if move != 'NONE':
                        try:
                            col = ord(move[0]) - 65  # A=0, B=1, etc.
                            row = int(move[1:]) - 1  # 1=0, 2=1, etc.
                            opponent_color = 'black' if player == 'B' else 'white'
                            
                            print(f"[RAW IA DEBUG] Application du coup {move} ({row},{col}) pour {opponent_color}")
                            
                            # Vérifier que le coup est valide
                            if is_valid_move(self.board, row, col, opponent_color):
                                # Appliquer le coup
                                flips = get_flips(self.board, row, col, opponent_color)
                                self.board[row][col] = opponent_color
                                for fx, fy in flips:
                                    self.board[fx][fy] = opponent_color
                                print(f"[RAW IA DEBUG] Coup appliqué avec succès, {len(flips)} pions retournés")
                            else:
                                print(f"[RAW IA ERROR] Le coup {move} n'est pas valide !")
                        except Exception as e:
                            print(f"[RAW IA ERROR] Erreur lors de l'application du coup : {e}")
                
                player_name = "Noir" if player == 'B' else "Blanc"
                print(f"[RAW IA] {player_name} a joué : {move}")
                
                if self.board:
                    self.print_board()
                
                # C'est maintenant notre tour
                self.my_turn = True
                self.game_active = True
                self.current_player = 'white' if player == 'B' else 'black'
                
                print(f"[RAW IA DEBUG] État après réception - my_turn: {self.my_turn}, game_active: {self.game_active}")
                
                # Plus besoin d'envoyer OK selon le nouveau protocole
                # self.send_message('-1')
                
                # L'IA joue après un délai
                print("[RAW IA] Planification du coup dans 1 seconde...")
                threading.Timer(1.0, self.make_ai_move).start()
                
            else:
                print(f"[RAW IA ERROR] Message move invalide - pas assez d'arguments : {args}")
                    
        elif code == 2:  # Game end
            if len(args) >= 1:
                winner = args[0]
                if winner == 'B':
                    print("[RAW IA] Fin de partie - Les noirs ont gagné !")
                elif winner == 'W':
                    print("[RAW IA] Fin de partie - Les blancs ont gagné !")
                else:
                    print("[RAW IA] Fin de partie - Match nul !")
                    
                self.game_active = False
                self.my_turn = False
                # Plus besoin d'envoyer OK
                # self.send_message('-1')
                
        elif code == 3:  # Opponent resigned
            print("[RAW IA] L'adversaire a abandonné - IA a gagné !")
            self.game_active = False
            self.my_turn = False
            # Plus besoin d'envoyer OK
            # self.send_message('-1')
            
        elif code == -1:  # OK acknowledgment
            print("[RAW IA] Acquittement reçu")
            
        elif code == -3:  # Illegal move
            print("[RAW IA ERROR] Coup illégal ! Tentative d'un autre coup...")
            threading.Timer(0.5, self.make_ai_move).start()
            
        elif code == -5:  # Message misunderstood
            print("[RAW IA ERROR] Le serveur n'a pas compris notre message")
            
        else:
            print(f"[RAW IA] Code non géré : {code}")
    
    def print_board(self):
        """Affiche le plateau de jeu"""
        if not self.board:
            print("[RAW IA DEBUG] Aucun board à afficher")
            return
            
        print("\n   A B C D E F G H")
        for i, row in enumerate(self.board):
            line = f"{i+1}  "
            for cell in row:
                if cell == 'black':
                    line += "● "
                elif cell == 'white':
                    line += "○ "
                else:
                    line += ". "
            print(line)
        print()
        
        # Compter les pions
        black_count = sum(row.count('black') for row in self.board)
        white_count = sum(row.count('white') for row in self.board)
        print(f"Score - Noir: {black_count}, Blanc: {white_count}")
    
    def make_ai_move(self):
        """L'IA fait un coup"""
        print(f"[RAW IA DEBUG] make_ai_move appelé - my_turn: {self.my_turn}, game_active: {self.game_active}, connected: {self.connected}")
        
        if not self.my_turn or not self.game_active or not self.connected:
            print(f"[RAW IA DEBUG] Conditions non remplies pour jouer")
            return
            
        # S'assurer qu'on a un board valide
        if not self.board:
            print(f"[RAW IA DEBUG] Pas de board, initialisation par défaut")
            self.board = initial_board()
            
        # Déterminer la couleur de l'IA
        if self.role == 'P1':
            my_color = 'black'
            my_color_protocol = 'B'
        else:
            my_color = 'white'
            my_color_protocol = 'W'
        
        print(f"[RAW IA] Réflexion en cours pour {my_color}...")
        
        try:
            # Vérifier d'abord s'il y a des coups valides avec la fonction de base
            valid_moves_basic = []
            for row in range(8):
                for col in range(8):
                    if is_valid_move(self.board, row, col, my_color):
                        valid_moves_basic.append((row, col))
            
            print(f"[RAW IA DEBUG] Coups valides trouvés (basique) : {len(valid_moves_basic)}")
            
            # Vérifier si la partie est finie avant de jouer
            winner = self.check_game_end()
            if winner is not None:
                print(f"[RAW IA] Fin de partie détectée - Gagnant: {winner}")
                self.send_message(f'2|{winner}')
                self.game_active = False
                self.my_turn = False
                return
            
            # Use Enhanced AI to get the best move
            best_move = self.ai.get_move(self.board, my_color)
            print(f"[RAW IA DEBUG] Meilleur coup de l'IA : {best_move}")
            
            if best_move:
                row, col = best_move
                move_notation = chr(65 + col) + str(row + 1)
                print(f"[RAW IA] Coup choisi par l'IA avancée : {move_notation}")
                
                # Appliquer le coup au board local
                new_board = self.ai.make_move_on_board_cloned(self.board, row, col, my_color)
                self.board = new_board
                
                # Envoyer juste le coup sans JSON
                message = f'1|{move_notation}|{my_color_protocol}'
                print(f"[RAW IA DEBUG] Envoi du message : {message}")
                self.send_message(message)
                
                # Vérifier si la partie est finie après notre coup
                winner = self.check_game_end()
                if winner is not None:
                    print(f"[RAW IA] Fin de partie après notre coup - Gagnant: {winner}")
                    self.send_message(f'2|{winner}')
                    self.game_active = False
                    self.my_turn = False
                    return
                
            elif valid_moves_basic:
                # Si l'IA n'a pas trouvé de coup mais qu'il y en a, utiliser un coup aléatoire
                row, col = random.choice(valid_moves_basic)
                move_notation = chr(65 + col) + str(row + 1)
                print(f"[RAW IA] Coup de secours aléatoire : {move_notation}")
                
                # Appliquer le coup manuellement
                new_board = [row[:] for row in self.board]
                flips = get_flips(new_board, row, col, my_color)
                new_board[row][col] = my_color
                for fx, fy in flips:
                    new_board[fx][fy] = my_color
                
                self.board = new_board
                
                # Envoyer juste le coup sans JSON
                message = f'1|{move_notation}|{my_color_protocol}'
                print(f"[RAW IA DEBUG] Envoi du coup de secours : {message}")
                self.send_message(message)
                
                # Vérifier si la partie est finie après notre coup
                winner = self.check_game_end()
                if winner is not None:
                    print(f"[RAW IA] Fin de partie après notre coup de secours - Gagnant: {winner}")
                    self.send_message(f'2|{winner}')
                    self.game_active = False
                    self.my_turn = False
                    return
            else:
                # Pas de coup possible, passer
                print(f"[RAW IA] Aucun coup possible, passage du tour")
                message = f'1|NONE|{my_color_protocol}'
                print(f"[RAW IA DEBUG] Envoi du passage : {message}")
                self.send_message(message)
                
                # Vérifier si la partie est finie après notre passage
                winner = self.check_game_end()
                if winner is not None:
                    print(f"[RAW IA] Fin de partie après passage - Gagnant: {winner}")
                    self.send_message(f'2|{winner}')
                    self.game_active = False
                    self.my_turn = False
                    return
                
        except Exception as e:
            print(f"[RAW IA ERROR] Erreur dans l'IA avancée : {e}")
            import traceback
            traceback.print_exc()
            
            # Fallback to random move if AI fails
            valid_moves = []
            try:
                for row in range(8):
                    for col in range(8):
                        if self.board and is_valid_move(self.board, row, col, my_color):
                            move_notation = chr(65 + col) + str(row + 1)
                            valid_moves.append(move_notation)
                
                if valid_moves:
                    chosen_move = random.choice(valid_moves)
                    print(f"[RAW IA] Coup d'urgence aléatoire : {chosen_move}")
                    message = f'1|{chosen_move}|{my_color_protocol}'
                    self.send_message(message)
                else:
                    message = f'1|NONE|{my_color_protocol}'
                    self.send_message(message)
            except Exception as fallback_error:
                print(f"[RAW IA ERROR] Erreur même dans le fallback : {fallback_error}")
        
        self.my_turn = False
        print(f"[RAW IA DEBUG] Fin de make_ai_move, my_turn maintenant False")
    
    def run(self):
        """Boucle principale de l'IA"""
        if not self.connect_to_server():
            return
            
        print("\n=== IA RAW SOCKET OTHELLO ===")
        print("L'IA joue automatiquement via TCP...")
        
        # Attendre un peu puis initier la partie si on est P2
        time.sleep(2)
        self.role = 'P2'  # Assumer qu'on est P2 (blanc)
        print("[RAW IA] Initialisation de la partie en tant que P2...")
        self.send_message('0')  # Initier la partie
        
        # Boucle de réception des messages
        try:
            while self.connected:
                message = self.receive_message()
                if message:
                    self.handle_message(message)
                else:
                    break
                time.sleep(0.1)  # Petite pause pour éviter la surcharge CPU
        except KeyboardInterrupt:
            print("\n[RAW IA] Arrêt de l'IA...")
        
        if self.socket:
            self.socket.close()
        print("[RAW IA] Déconnexion")
    
    def check_game_end(self):
        """Vérifie si la partie est terminée et retourne le gagnant"""
        if not self.board:
            return None
            
        # Vérifier les coups valides pour les deux joueurs
        black_moves = []
        white_moves = []
        for row in range(8):
            for col in range(8):
                if is_valid_move(self.board, row, col, 'black'):
                    black_moves.append((row, col))
                if is_valid_move(self.board, row, col, 'white'):
                    white_moves.append((row, col))
        
        # Si les deux joueurs n'ont plus de coups valides, la partie est finie
        if not black_moves and not white_moves:
            # Compter les pions
            black_count = sum(row.count('black') for row in self.board)
            white_count = sum(row.count('white') for row in self.board)
            
            print(f"[RAW IA DEBUG] Fin de partie détectée - Noir: {black_count}, Blanc: {white_count}")
            
            if black_count > white_count:
                return 'B'
            elif white_count > black_count:
                return 'W'
            else:
                return 'NONE'
        
        return None

def run_raw_socket_ai_client(server_ip, server_port):
    """Lance le client IA raw socket"""
    client = RawSocketAIClient(server_ip, server_port)
    client.run()

class RawSocketAIServer:
    """Serveur IA utilisant des sockets TCP bruts avec IA intégrée"""
    def __init__(self, port):
        self.port = port
        self.socket = None
        self.clients = {}
        self.ai = EnhancedAI()
        self.board = initial_board()
        self.current_player = 'black'
        self.server_role = 'P1'  # Le serveur joue en tant que P1 (noir)
        
    def check_game_end(self):
        """Vérifie si la partie est terminée et retourne le gagnant"""
        if not self.board:
            return None
            
        # Vérifier les coups valides pour les deux joueurs
        black_moves = []
        white_moves = []
        for row in range(8):
            for col in range(8):
                if is_valid_move(self.board, row, col, 'black'):
                    black_moves.append((row, col))
                if is_valid_move(self.board, row, col, 'white'):
                    white_moves.append((row, col))
        
        # Si les deux joueurs n'ont plus de coups valides, la partie est finie
        if not black_moves and not white_moves:
            # Compter les pions
            black_count = sum(row.count('black') for row in self.board)
            white_count = sum(row.count('white') for row in self.board)
            
            print(f"[RAW IA SERVER DEBUG] Fin de partie détectée - Noir: {black_count}, Blanc: {white_count}")
            
            if black_count > white_count:
                return 'B'
            elif white_count > black_count:
                return 'W'
            else:
                return 'NONE'
        
        return None
        
    def start_server(self):
        """Démarre le serveur TCP avec IA"""
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.socket.bind(('0.0.0.0', self.port))
        self.socket.listen(1)  # Un seul client attendu
        print(f"[RAW IA SERVER] Serveur IA TCP démarré sur port {self.port}")
        print(f"[RAW IA SERVER] Attente d'un client IA (Blanc)...")
        
        try:
            client_sock, addr = self.socket.accept()
            print(f"[RAW IA SERVER] Client IA connecté : {addr}")
            
            self.clients[client_sock] = {
                'role': 'P2',
                'addr': addr,
                'connected_at': time.time()
            }
            
            # Démarrer la partie
            self.handle_client(client_sock)
            
        except Exception as e:
            print(f"[RAW IA SERVER ERROR] Erreur : {e}")
        finally:
            if self.socket:
                self.socket.close()
    
    def handle_client(self, client_sock):
        """Gère la communication avec le client IA"""
        try:
            while True:
                data = client_sock.recv(1024).decode('utf-8').strip()
                if not data:
                    break
                    
                print(f"[RAW IA SERVER] Reçu : {data}")
                self.process_message(client_sock, data)
                
        except Exception as e:
            print(f"[RAW IA SERVER ERROR] Erreur client : {e}")
        finally:
            client_sock.close()
            print("[RAW IA SERVER] Client déconnecté")
    
    def process_message(self, client_sock, message):
        """Traite un message reçu du client"""
        # Nettoyer le message de tout caractère de fin de ligne
        clean_message = message.strip()
        parts = clean_message.split('|')
        try:
            code = int(parts[0])
            args = parts[1:] if len(parts) > 1 else []
        except:
            print(f"[RAW IA SERVER ERROR] Message invalide : '{clean_message}'")
            self.send_to_client(client_sock, "-5")  # Message misunderstood
            return
            
        print(f"[RAW IA SERVER DEBUG] Code reçu: {code}, Args: {args}")
            
        if code == 0:  # Game initiation par P2
            print("[RAW IA SERVER] Partie initiée par le client P2")
            # Plus besoin d'acquitter selon le nouveau protocole
            # self.send_to_client(client_sock, "-1")
            
            # L'IA serveur (noir) joue en premier
            print("[RAW IA SERVER] IA Serveur (Noir) commence la partie")
            self.board = initial_board()  # S'assurer que le board est initialisé
            self.print_board()
            
            # Démarrer le premier coup après un délai
            print("[RAW IA SERVER] Planification du premier coup...")
            threading.Timer(1.0, lambda: self.make_server_ai_move(client_sock)).start()
            
        elif code == 1:  # Move du client
            if len(args) >= 2:  # Au minimum move et player
                move = args[0]
                player_color = args[1]
                
                # Appliquer manuellement le coup du client
                if move != 'NONE':
                    try:
                        col = ord(move[0]) - 65  # A=0, B=1, etc.
                        row = int(move[1:]) - 1  # 1=0, 2=1, etc.
                        client_color = 'white' if player_color == 'W' else 'black'
                        
                        print(f"[RAW IA SERVER DEBUG] Application du coup {move} ({row},{col}) pour {client_color}")
                        
                        # Vérifier que le coup est valide
                        if is_valid_move(self.board, row, col, client_color):
                            # Appliquer le coup
                            flips = get_flips(self.board, row, col, client_color)
                            self.board[row][col] = client_color
                            for fx, fy in flips:
                                self.board[fx][fy] = client_color
                            print(f"[RAW IA SERVER DEBUG] Coup client appliqué avec succès, {len(flips)} pions retournés")
                        else:
                            print(f"[RAW IA SERVER ERROR] Le coup {move} n'est pas valide !")
                    except Exception as e:
                        print(f"[RAW IA SERVER ERROR] Erreur lors de l'application du coup : {e}")
                
                print(f"[RAW IA SERVER] Client (Blanc) a joué : {move}")
                self.print_board()
                
                # Plus besoin d'acquitter
                # self.send_to_client(client_sock, "-1")
                
                # À notre tour de jouer
                print("[RAW IA SERVER] Au tour de l'IA Serveur...")
                threading.Timer(1.0, lambda: self.make_server_ai_move(client_sock)).start()
                    
            else:
                print(f"[RAW IA SERVER ERROR] Format de message invalide pour le code 1")
                self.send_to_client(client_sock, "-5")
    
        elif code == 2:  # Game end reçu du client
            if len(args) >= 1:
                winner = args[0]
                print(f"[RAW IA SERVER] Fin de partie reçue du client - Gagnant: {winner}")
                # Acquitter selon le protocole
                self.send_to_client(client_sock, "-1")
                
        elif code == -1:  # OK du client
            print("[RAW IA SERVER] Acquittement reçu du client")
            
        else:
            print(f"[RAW IA SERVER] Code non géré : {code}")
    
    def make_server_ai_move(self, client_sock=None):
        """L'IA serveur fait un coup"""
        print("[RAW IA SERVER] === Début de réflexion de l'IA Serveur (Noir) ===")
        
        try:
            # Vérifier d'abord s'il y a des coups valides avec la fonction de base
            valid_moves_basic = []
            for row in range(8):
                for col in range(8):
                    if is_valid_move(self.board, row, col, 'black'):
                        valid_moves_basic.append((row, col))
            
            print(f"[RAW IA SERVER DEBUG] Coups valides trouvés (basique) : {len(valid_moves_basic)}")
            
            # Vérifier si la partie est finie avant de jouer
            winner = self.check_game_end()
            if winner is not None:
                print(f"[RAW IA SERVER] Fin de partie détectée - Gagnant: {winner}")
                if client_sock:
                    self.send_to_client(client_sock, f'2|{winner}')
                return
            
            # L'IA serveur joue toujours en noir
            best_move = self.ai.get_move(self.board, 'black')
            print(f"[RAW IA SERVER DEBUG] Meilleur coup de l'IA : {best_move}")
            
            if best_move:
                row, col = best_move
                move_notation = chr(65 + col) + str(row + 1)
                print(f"[RAW IA SERVER] IA Serveur joue : {move_notation}")
                
                # Appliquer le coup au board
                self.board = self.ai.make_move_on_board_cloned(self.board, row, col, 'black')
                self.print_board()
                
                # Envoyer le coup au client sans JSON
                if client_sock:
                    message = f'1|{move_notation}|B'
                    print(f"[RAW IA SERVER DEBUG] Envoi du message : {message}")
                    self.send_to_client(client_sock, message)
                
                # Vérifier si la partie est finie après notre coup
                winner = self.check_game_end()
                if winner is not None:
                    print(f"[RAW IA SERVER] Fin de partie après notre coup - Gagnant: {winner}")
                    if client_sock:
                        self.send_to_client(client_sock, f'2|{winner}')
                    return
                
            elif valid_moves_basic:
                # Si l'IA n'a pas trouvé de coup mais qu'il y en a, utiliser un coup aléatoire
                row, col = random.choice(valid_moves_basic)
                move_notation = chr(65 + col) + str(row + 1)
                print(f"[RAW IA SERVER] Coup de secours aléatoire : {move_notation}")
                
                # Appliquer le coup manuellement
                new_board = [row[:] for row in self.board]
                flips = get_flips(new_board, row, col, 'black')
                new_board[row][col] = 'black'
                for fx, fy in flips:
                    new_board[fx][fy] = 'black'
                
                self.board = new_board
                self.print_board()
                
                if client_sock:
                    message = f'1|{move_notation}|B'
                    print(f"[RAW IA SERVER DEBUG] Envoi du coup de secours : {message}")
                    self.send_to_client(client_sock, message)
                
                # Vérifier si la partie est finie après notre coup
                winner = self.check_game_end()
                if winner is not None:
                    print(f"[RAW IA SERVER] Fin de partie après notre coup de secours - Gagnant: {winner}")
                    if client_sock:
                        self.send_to_client(client_sock, f'2|{winner}')
                    return
            else:
                print("[RAW IA SERVER] Aucun coup possible pour l'IA Serveur")
                if client_sock:
                    message = f'1|NONE|B'
                    print(f"[RAW IA SERVER DEBUG] Envoi du passage : {message}")
                    self.send_to_client(client_sock, message)
                
                # Vérifier si la partie est finie après notre passage
                winner = self.check_game_end()
                if winner is not None:
                    print(f"[RAW IA SERVER] Fin de partie après passage - Gagnant: {winner}")
                    if client_sock:
                        self.send_to_client(client_sock, f'2|{winner}')
                    return
                    
        except Exception as e:
            print(f"[RAW IA SERVER ERROR] Erreur IA : {e}")
            import traceback
            traceback.print_exc()
        
        print("[RAW IA SERVER] === Fin de réflexion de l'IA Serveur ===")
    
    def send_to_client(self, client_sock, message):
        """Envoie un message au client"""
        try:
            # S'assurer qu'il n'y a qu'un seul \n à la fin
            clean_message = message.strip() + '\n'
            client_sock.send(clean_message.encode('utf-8'))
            print(f"[RAW IA SERVER] Envoyé : {message}")
        except Exception as e:
            print(f"[RAW IA SERVER ERROR] Impossible d'envoyer : {e}")
    
    def print_board(self):
        """Affiche le plateau de jeu"""
        print("\n   A B C D E F G H")
        for i, row in enumerate(self.board):
            line = f"{i+1}  "
            for cell in row:
                if cell == 'black':
                    line += "● "
                elif cell == 'white':
                    line += "○ "
                else:
                    line += ". "
            print(line)
        print()
        
        # Compter les pions
        black_count = sum(row.count('black') for row in self.board)
        white_count = sum(row.count('white') for row in self.board)
        print(f"Score - Noir: {black_count}, Blanc: {white_count}")

def run_raw_socket_ai_server(port):
    """Lance le serveur IA raw socket"""
    server = RawSocketAIServer(port)
    server.start_server()

def main():
    parser = argparse.ArgumentParser(description='Othello Game Server/Client')
    parser.add_argument('--mode', choices=['server', 'client'], help='Run as server or client')
    parser.add_argument('--ip', help='Server IP address (required for client mode)')
    parser.add_argument('--port', type=int, default=4321, help='Port number (default: 4321)')
    parser.add_argument('--client-port', type=int, help='Port for client web interface (default: server-port + 1)')
    parser.add_argument('--ai-vs-ai', action='store_true', help='Enable AI vs AI mode')
    parser.add_argument('--no-web', action='store_true', help='Console mode without web interface')
    parser.add_argument('--raw-socket', action='store_true', help='Use raw TCP sockets instead of SocketIO')
    
    args = parser.parse_args()
    
    if args.mode == 'client' and not args.ip:
        parser.error("Client mode requires --ip argument")
    
    # Configuration globale pour le mode réseau
    app.config['SERVER_IP'] = args.ip if args.mode == 'client' else None
    app.config['IS_SERVER'] = args.mode == 'server'
    app.config['AI_VS_AI'] = args.ai_vs_ai
    app.config['GAME_SERVER_PORT'] = args.port
    
    # Mode console sans interface web
    if args.no_web:
        if args.raw_socket:
            # Mode raw sockets TCP
            if args.mode == 'server':
                if args.ai_vs_ai:
                    print(f"[RAW IA SERVER] Mode serveur IA vs IA TCP sur port {args.port}")
                    print(f"[RAW IA SERVER] Le serveur joue en tant que Noir (P1)")
                    print(f"[RAW IA SERVER] Attente d'un client IA (Blanc)...")
                    print(f"[RAW IA SERVER] Compatible avec tous les clients TCP utilisant le protocole Othello")
                    run_raw_socket_ai_server(args.port)
                else:
                    print(f"[RAW SERVER] Mode serveur TCP sur port {args.port}")
                    print(f"[RAW SERVER] Compatible avec tous les clients utilisant des sockets TCP")
                    run_raw_socket_server(args.port)
            elif args.mode == 'client':
                if args.ai_vs_ai:
                    print(f"[RAW IA CLIENT] Mode client IA TCP")
                    print(f"[RAW IA CLIENT] Connexion au serveur {args.ip}:{args.port}")
                    print(f"[RAW IA CLIENT] IA joue en tant que Blanc (P2)")
                    print(f"[RAW IA CLIENT] Compatible avec tous les serveurs TCP utilisant le protocole Othello")
                    run_raw_socket_ai_client(args.ip, args.port)
                else:
                    print(f"[RAW CLIENT] Mode client TCP")
                    print(f"[RAW CLIENT] Connexion au serveur {args.ip}:{args.port}")
                    run_raw_socket_client(args.ip, args.port)
            return
            
        # Mode SocketIO (comportement original)
        if args.mode == 'server':
            if args.ai_vs_ai:
                print(f"[SERVER AI] Mode serveur IA vs IA sur port {args.port}")
                print(f"[SERVER AI] Le serveur joue en tant que Noir (P1)")
                print(f"[SERVER AI] Attente d'un client IA (Blanc)...")
                
                # Lancer le serveur avec IA intégrée
                run_ai_server_console(args.port)
            else:
                print(f"[SERVER CONSOLE] Mode serveur console sur port {args.port}")
                print(f"[SERVER CONSOLE] Attente des connexions clients...")
                print(f"[SERVER CONSOLE] Les clients peuvent se connecter sur votre IP")
                
                # Serveur SocketIO pur sans Flask web
                socketio.run(app, host='0.0.0.0', port=args.port, debug=False)
            
        elif args.mode == 'client':
            if args.ai_vs_ai:
                print(f"[CLIENT AI] Mode client IA")
                print(f"[CLIENT AI] Connexion au serveur {args.ip}:{args.port}")
                print(f"[CLIENT AI] IA joue en tant que Blanc (P2)")
                
                # Lancer le client IA
                run_ai_client_console(args.ip, args.port)
            else:
                print(f"[CLIENT CONSOLE] Mode client console")
                print(f"[CLIENT CONSOLE] Connexion au serveur {args.ip}:{args.port}")
                print(f"[CLIENT CONSOLE] Interface console interactive")
                
                # Lancer le client console
                run_console_client(args.ip, args.port)
        else:
            parser.error("--no-web requires --mode server or --mode client")
        return
    
    # Mode avec interface web (comportement normal)
    if args.mode == 'client':
        app.config['FORCE_SERVER_IP'] = args.ip
        
        # Port pour l'interface web du client (différent du serveur de jeu)
        client_web_port = args.client_port if args.client_port else (args.port + 1)
        
        print(f"[CLIENT] Mode client activé")
        print(f"[CLIENT] Interface web locale sur http://localhost:{client_web_port}")
        print(f"[CLIENT] Connexion au serveur de jeu sur {args.ip}:{args.port}")
        print(f"[CLIENT] Accédez à http://localhost:{client_web_port} pour jouer")
        
        # En mode client : serveur web minimal sans logique de jeu SocketIO
        # On crée une app Flask simple sans les gestionnaires SocketIO
        client_app = Flask(__name__, template_folder='templates', static_folder='static')
        client_app.config.update(app.config)
        
        @client_app.route('/')
        def client_index():
            return render_template('index.html')
        
        @client_app.route('/get_server_config')
        def client_get_server_config():
            return jsonify({
                'server_ip': client_app.config.get('SERVER_IP'),
                'server_port': client_app.config.get('GAME_SERVER_PORT'),
                'is_server': False,
                'ai_vs_ai': client_app.config.get('AI_VS_AI'),
                'force_server_ip': client_app.config.get('FORCE_SERVER_IP')
            })
        
        client_app.run(host='127.0.0.1', port=client_web_port, debug=False)
    else:
        print(f"[SERVER] Mode serveur activé sur 0.0.0.0:{args.port}")
        print(f"[SERVER] Serveur de jeu et interface web disponibles")
        print(f"[SERVER] Les clients peuvent se connecter via votre IP réseau")
        
        # En mode serveur : serveur complet avec SocketIO
        socketio.run(app, host='0.0.0.0', port=args.port, debug=False)

if __name__ == '__main__':
    main()
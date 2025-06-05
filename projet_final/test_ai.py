import numpy as np
import random
import time
import itertools

class OthelloGame:
    def __init__(self):
        self.board = self.initial_board()
        self.current_player = 'black'

    def initial_board(self):
        board = [[None for _ in range(8)] for _ in range(8)]
        board[3][3] = 'white'
        board[3][4] = 'black'
        board[4][3] = 'black'
        board[4][4] = 'white'
        return board

    def get_opponent(self, color):
        return 'white' if color == 'black' else 'black'

    def is_valid_move(self, board, row, col, color):
        if board[row][col] is not None:
            return False
        directions = [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]
        opponent = self.get_opponent(color)
        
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

    def get_valid_moves(self, board, color):
        valid_moves = []
        for row in range(8):
            for col in range(8):
                if self.is_valid_move(board, row, col, color):
                    valid_moves.append((row, col))
        return valid_moves

    def get_flips(self, board, row, col, color):
        flips = []
        directions = [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]
        opponent = self.get_opponent(color)
        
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

    def make_move(self, row, col):
        if not self.is_valid_move(self.board, row, col, self.current_player):
            return False
            
        self.board[row][col] = self.current_player
        flips = self.get_flips(self.board, row, col, self.current_player)
        
        for fx, fy in flips:
            self.board[fx][fy] = self.current_player
            
        self.current_player = self.get_opponent(self.current_player)
        return True

    def is_game_over(self):
        # Vérifier si le plateau est plein
        if all(self.board[r][c] is not None for r in range(8) for c in range(8)):
            return True
            
        # Vérifier si aucun joueur n'a de coups valides
        black_moves = self.get_valid_moves(self.board, 'black')
        white_moves = self.get_valid_moves(self.board, 'white')
        return len(black_moves) == 0 and len(white_moves) == 0

    def get_score(self):
        black_count = sum(row.count('black') for row in self.board)
        white_count = sum(row.count('white') for row in self.board)
        return {'black': black_count, 'white': white_count}

class MinimaxAI:
    def __init__(self, depth=4):
        self.depth = depth
        # Matrice d'évaluation statique pour Othello
        self.evaluation_matrix = [
            [120, -20, 20, 5, 5, 20, -20, 120],
            [-20, -40, -5, -5, -5, -5, -40, -20],
            [20, -5, 15, 3, 3, 15, -5, 20],
            [5, -5, 3, 3, 3, 3, -5, 5],
            [5, -5, 3, 3, 3, 3, -5, 5],
            [20, -5, 15, 3, 3, 15, -5, 20],
            [-20, -40, -5, -5, -5, -5, -40, -20],
            [120, -20, 20, 5, 5, 20, -20, 120]
        ]

    def get_valid_moves(self, board, color):
        valid_moves = []
        for i in range(8):
            for j in range(8):
                if self.is_valid_move(board, i, j, color):
                    valid_moves.append((i, j))
        return valid_moves

    def is_valid_move(self, board, row, col, color):
        if board[row][col] is not None:
            return False
        directions = [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]
        opponent = 'white' if color == 'black' else 'black'
        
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

    def make_move(self, board, row, col, color):
        new_board = [row[:] for row in board]  # Deep copy
        new_board[row][col] = color
        
        directions = [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]
        opponent = 'white' if color == 'black' else 'black'
        
        for dx, dy in directions:
            x, y = row + dx, col + dy
            to_flip = []
            
            while 0 <= x < 8 and 0 <= y < 8:
                if new_board[x][y] is None:
                    break
                if new_board[x][y] == color:
                    for fx, fy in to_flip:
                        new_board[fx][fy] = color
                    break
                to_flip.append((x, y))
                x += dx
                y += dy
        return new_board

    def evaluate_board(self, board, color):
        score = 0
        opponent = 'white' if color == 'black' else 'black'
        
        # Évaluation statique basée sur la position des pions
        for i in range(8):
            for j in range(8):
                if board[i][j] == color:
                    score += self.evaluation_matrix[i][j]
                elif board[i][j] == opponent:
                    score -= self.evaluation_matrix[i][j]
        
        # Bonus pour la mobilité (nombre de coups valides)
        my_moves = len(self.get_valid_moves(board, color))
        opponent_moves = len(self.get_valid_moves(board, opponent))
        score += (my_moves - opponent_moves) * 10
        
        # Bonus pour la stabilité (coins et bords)
        corners = [(0,0), (0,7), (7,0), (7,7)]
        for i, j in corners:
            if board[i][j] == color:
                score += 100
            elif board[i][j] == opponent:
                score -= 100
        
        return score

    def minimax(self, board, depth, alpha, beta, maximizing_player, color):
        if depth == 0:
            return self.evaluate_board(board, color)
        
        opponent = 'white' if color == 'black' else 'black'
        valid_moves = self.get_valid_moves(board, color if maximizing_player else opponent)
        
        if not valid_moves:
            # Si aucun coup n'est possible, on passe au joueur suivant
            if not self.get_valid_moves(board, opponent if maximizing_player else color):
                # Si aucun des deux joueurs ne peut jouer, fin de partie
                my_count = sum(row.count(color) for row in board)
                opponent_count = sum(row.count(opponent) for row in board)
                if my_count > opponent_count:
                    return 10000
                elif my_count < opponent_count:
                    return -10000
                else:
                    return 0
            return self.minimax(board, depth - 1, alpha, beta, not maximizing_player, color)
        
        if maximizing_player:
            max_eval = float('-inf')
            for move in valid_moves:
                new_board = self.make_move(board, move[0], move[1], color)
                eval = self.minimax(new_board, depth - 1, alpha, beta, False, color)
                max_eval = max(max_eval, eval)
                alpha = max(alpha, eval)
                if beta <= alpha:
                    break
            return max_eval
        else:
            min_eval = float('inf')
            for move in valid_moves:
                new_board = self.make_move(board, move[0], move[1], opponent)
                eval = self.minimax(new_board, depth - 1, alpha, beta, True, color)
                min_eval = min(min_eval, eval)
                beta = min(beta, eval)
                if beta <= alpha:
                    break
            return min_eval

    def get_best_move(self, board, color):
        valid_moves = self.get_valid_moves(board, color)
        if not valid_moves:
            return None
        
        best_score = float('-inf')
        best_move = None
        
        for move in valid_moves:
            new_board = self.make_move(board, move[0], move[1], color)
            score = self.minimax(new_board, self.depth - 1, float('-inf'), float('inf'), False, color)
            if score > best_score:
                best_score = score
                best_move = move
        
        return best_move

class Zobrist:
    def __init__(self):
        # Pre-compute random numbers for better performance
        self.table = [[[random.randint(0, 0xFFFFFFFF) for _ in range(2)] for _ in range(8)] for _ in range(8)]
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
        self.max_size = 1000000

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
        if len(self.table) >= self.max_size:
            # Remove oldest entry
            self.table.pop(next(iter(self.table)))
        self.table[hash_value] = {'score': score, 'depth': depth, 'flag': flag}

class HardAI:
    def __init__(self):
        self.weights = {
            'corner': 80,
            'edge': 15,
            'mobility': 8,
            'stability': 10,
            'parity': 3
        }
        self.total_time = 0
        self.max_time = 0
        self.move_count = 0
        self.time_limit = 5.0  # 5 seconds per move
        self.history_table = {}  # For history heuristic
        self.killer_moves = [[None, None] for _ in range(64)]  # For killer move heuristic
        self.nodes_searched = 0
        self.transposition_table = {}
        self.quiescence_depth = 3  # Depth for quiescence search
        self.defensive_mode = False  # Track defensive mode state
        self.defensive_threshold = 0.6  # Threshold to trigger defensive mode
        
        # Adaptive learning parameters
        self.learning_rate = 0.1
        self.position_history = {}  # Store positions and their outcomes
        self.move_quality_history = {}  # Store move quality metrics
        self.successful_patterns = set()  # Store successful patterns
        self.failed_patterns = set()  # Store failed patterns
        
        # Defensive weights (more conservative)
        self.defensive_weights = {
            'corner': 100,  # Even more important in defensive mode
            'edge': 20,     # More important in defensive mode
            'mobility': 5,  # Less important in defensive mode
            'stability': 15, # More important in defensive mode
            'parity': 2     # Less important in defensive mode
        }
        
        # Enhanced pattern recognition
        self.patterns = {
            'corner_trap': [
                [(0, 0), (0, 1), (1, 0)],  # Top-left corner trap
                [(0, 7), (0, 6), (1, 7)],  # Top-right corner trap
                [(7, 0), (7, 1), (6, 0)],  # Bottom-left corner trap
                [(7, 7), (7, 6), (6, 7)]   # Bottom-right corner trap
            ],
            'edge_trap': [
                [(0, 2), (0, 3), (0, 4), (0, 5)],  # Top edge trap
                [(7, 2), (7, 3), (7, 4), (7, 5)],  # Bottom edge trap
                [(2, 0), (3, 0), (4, 0), (5, 0)],  # Left edge trap
                [(2, 7), (3, 7), (4, 7), (5, 7)]   # Right edge trap
            ],
            'diagonal_trap': [
                [(1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, 6)],  # Main diagonal
                [(1, 6), (2, 5), (3, 4), (4, 3), (5, 2), (6, 1)]   # Anti-diagonal
            ],
            'wedge': [
                [(0, 1), (1, 0), (1, 1)],  # Top-left wedge
                [(0, 6), (1, 6), (1, 7)],  # Top-right wedge
                [(6, 0), (6, 1), (7, 1)],  # Bottom-left wedge
                [(6, 6), (6, 7), (7, 6)]   # Bottom-right wedge
            ],
            'bridge': [
                [(0, 3), (0, 4)],  # Top bridge
                [(7, 3), (7, 4)],  # Bottom bridge
                [(3, 0), (4, 0)],  # Left bridge
                [(3, 7), (4, 7)]   # Right bridge
            ],
            'wall': [
                [(0, 2), (0, 3), (0, 4), (0, 5)],  # Top wall
                [(7, 2), (7, 3), (7, 4), (7, 5)],  # Bottom wall
                [(2, 0), (3, 0), (4, 0), (5, 0)],  # Left wall
                [(2, 7), (3, 7), (4, 7), (5, 7)]   # Right wall
            ],
            'advanced_traps': [
                # Butterfly pattern
                [(1, 1), (1, 2), (2, 1), (2, 2)],
                [(1, 5), (1, 6), (2, 5), (2, 6)],
                [(5, 1), (5, 2), (6, 1), (6, 2)],
                [(5, 5), (5, 6), (6, 5), (6, 6)],
                # Diamond pattern
                [(2, 2), (2, 3), (3, 2), (3, 3)],
                [(2, 4), (2, 5), (3, 4), (3, 5)],
                [(4, 2), (4, 3), (5, 2), (5, 3)],
                [(4, 4), (4, 5), (5, 4), (5, 5)],
                # Arrow pattern
                [(1, 3), (2, 2), (2, 4), (3, 3)],
                [(1, 4), (2, 3), (2, 5), (3, 4)],
                [(4, 1), (3, 2), (5, 2), (4, 3)],
                [(5, 1), (4, 2), (6, 2), (5, 3)]
            ],
            'winning_patterns': [
                # Corner control patterns
                [(0, 0), (0, 1), (1, 0), (1, 1)],
                [(0, 6), (0, 7), (1, 6), (1, 7)],
                [(6, 0), (6, 1), (7, 0), (7, 1)],
                [(6, 6), (6, 7), (7, 6), (7, 7)],
                # Edge control patterns
                [(0, 2), (0, 3), (0, 4), (0, 5)],
                [(7, 2), (7, 3), (7, 4), (7, 5)],
                [(2, 0), (3, 0), (4, 0), (5, 0)],
                [(2, 7), (3, 7), (4, 7), (5, 7)]
            ]
        }
        
        # Endgame database for positions with 10 or fewer empty squares
        self.endgame_db = {}
        self.initialize_endgame_db()
        
        # Move history for pattern recognition
        self.move_history = []
        # Cache for move evaluations
        self.move_cache = {}

    def initialize_endgame_db(self):
        """Initialize the endgame database with pre-computed optimal moves."""
        # For positions with 10 or fewer empty squares
        for empty_count in range(1, 11):
            self.endgame_db[empty_count] = {}
            
            # Generate all possible board positions with empty_count empty squares
            positions = self.generate_endgame_positions(empty_count)
            
            for position in positions:
                # Calculate optimal move and score using perfect solver
                optimal_move, score = self.calculate_optimal_endgame_move(position)
                if optimal_move is not None:
                    self.endgame_db[empty_count][self.hash_position(position)] = (optimal_move, score)

    def generate_endgame_positions(self, empty_count):
        """Generate all possible endgame positions with given number of empty squares."""
        positions = []
        # Generate all possible combinations of empty squares
        empty_positions = [(r, c) for r in range(8) for c in range(8)]
        for empty_combo in itertools.combinations(empty_positions, empty_count):
            # Create a board with these empty positions
            board = [['black' for _ in range(8)] for _ in range(8)]
            for r, c in empty_combo:
                board[r][c] = None
            positions.append(board)
        return positions

    def calculate_optimal_endgame_move(self, position):
        """Calculate the optimal move for an endgame position using perfect solver."""
        # Count pieces to determine whose turn it is
        black_count = sum(1 for row in position for cell in row if cell == 'black')
        white_count = sum(1 for row in position for cell in row if cell == 'white')
        current_player = 'black' if black_count <= white_count else 'white'
        
        # Get valid moves
        valid_moves = self.get_valid_moves(position, current_player)
        if not valid_moves:
            return None, 0
        
        # Use perfect solver for endgame positions
        best_move = None
        best_score = float('-inf')
        
        for move in valid_moves:
            new_board = self.make_move(position, move[0], move[1], current_player)
            score = self.perfect_solver(new_board, current_player)
            
            if score > best_score:
                best_score = score
                best_move = move
        
        return best_move, best_score

    def perfect_solver(self, board, color):
        """Perfect solver for endgame positions using negamax with alpha-beta pruning."""
        opponent = 'white' if color == 'black' else 'black'
        
        # Check if game is over
        if not self.get_valid_moves(board, color) and not self.get_valid_moves(board, opponent):
            # Count pieces
            my_count = sum(1 for row in board for cell in row if cell == color)
            opp_count = sum(1 for row in board for cell in row if cell == opponent)
            if my_count > opp_count:
                return 10000
            elif my_count < opp_count:
                return -10000
            else:
                return 0
        
        # If current player has no moves, opponent's turn
        if not self.get_valid_moves(board, color):
            return -self.perfect_solver(board, opponent)
        
        # Try all moves
        best_score = float('-inf')
        for move in self.get_valid_moves(board, color):
            new_board = self.make_move(board, move[0], move[1], color)
            score = -self.perfect_solver(new_board, opponent)
            best_score = max(best_score, score)
        
        return best_score

    def get_opening_move(self, board, color):
        """Enhanced opening book move selection."""
        valid_moves = self.get_valid_moves(board, color)
        if not valid_moves:
            return None

        # Prioritize corners more aggressively
        corners = [(0,0), (0,7), (7,0), (7,7)]
        for corner in corners:
            if corner in valid_moves:
                return corner

        # Prioritize safe edge moves
        safe_edges = [(0,2), (0,3), (0,4), (0,5),  # Top edge
                     (7,2), (7,3), (7,4), (7,5),  # Bottom edge
                     (2,0), (3,0), (4,0), (5,0),  # Left edge
                     (2,7), (3,7), (4,7), (5,7)]  # Right edge
        for edge in safe_edges:
            if edge in valid_moves and not self.is_dangerous_pattern(edge, board, color):
                return edge

        # Check if we're in a known opening sequence
        if self.move_history:
            last_move = self.move_history[-1]
            for opening_type, opening_data in self.patterns.items():
                if last_move in opening_data.get('responses', {}):
                    for response in opening_data['responses'][last_move]:
                        if response in valid_moves:
                            return response

        # If no response found, try to find a new opening sequence
        for opening_type, opening_data in self.patterns.items():
            for move in opening_data['moves']:
                if move in valid_moves:
                    return move

        # Finally, return the move with highest evaluation
        best_move = valid_moves[0]
        best_score = float('-inf')
        for move in valid_moves:
            score = self.evaluate_move_quality(move, board, color)
            if score > best_score:
                best_score = score
                best_move = move
        return best_move

    def get_best_move(self, board, color):
        start_time = time.time()
        self.nodes_searched = 0
        
        # Check if we're in an endgame position
        empty_count = sum(cell is None for row in board for cell in row)
        if empty_count <= 10:
            # Check endgame database
            position_hash = self.hash_position(board)
            if position_hash in self.endgame_db[empty_count]:
                optimal_move, _ = self.endgame_db[empty_count][position_hash]
                if optimal_move in self.get_valid_moves(board, color):
                    return optimal_move
        
        # Check opening book with learning
        if self.is_opening(board):
            move = self.get_opening_move(board, color)
            if move:
                # Update learning parameters
                self.update_learning(board, move, 0)  # Neutral outcome for now
                end_time = time.time()
                self.total_time += (end_time - start_time)
                self.move_count += 1
                return move

        # Initialize search parameters
        tt = TranspositionTable()
        zobrist = Zobrist()
        moves = self.get_valid_moves(board, color)
        if not moves:
            return None

        # Calculate adaptive depth based on position and time
        empty_count = sum(cell is None for row in board for cell in row)
        piece_count = sum(1 for row in board for cell in row if cell is not None)
        mobility = len(moves)
        time_remaining = self.time_limit - (time.time() - start_time)

        # Enhanced adaptive depth with time management
        if empty_count <= 8:  # Endgame
            max_depth = min(empty_count + 2, 15)  # Deeper search in endgame
        elif empty_count <= 12:
            max_depth = min(empty_count, 10)
        elif piece_count > 50:
            max_depth = 10
        elif mobility <= 5:
            max_depth = 8
        else:
            max_depth = 6

        # Iterative deepening with time management
        best_move = None
        best_score = float('-inf')
        current_depth = 1
        
        while current_depth <= max_depth and (time.time() - start_time) < time_remaining:
            # Sort moves using history heuristic and learning
            sorted_moves = self.sort_moves_advanced(moves, board, color, current_depth)
            
            for move in sorted_moves:
                if (time.time() - start_time) >= time_remaining:
                    break
                    
                new_board = self.make_move(board, move[0], move[1], color)
                hash_value = zobrist.hash_board(new_board)
                
                # Principal Variation Search with aspiration windows
                if move == sorted_moves[0]:
                    score = -self.pvs(new_board, current_depth - 1, float('-inf'), float('inf'),
                                    'white' if color == 'black' else 'black', tt, zobrist, hash_value)
                else:
                    # Try narrow window first
                    score = -self.pvs(new_board, current_depth - 1, -best_score - 1, -best_score,
                                    'white' if color == 'black' else 'black', tt, zobrist, hash_value)
                    if score > best_score:
                        # If failed, try full window
                        score = -self.pvs(new_board, current_depth - 1, float('-inf'), -best_score,
                                        'white' if color == 'black' else 'black', tt, zobrist, hash_value)
                
                if score > best_score:
                    best_score = score
                    best_move = move
                    
                    # Update history heuristic
                    self.update_history_heuristic(move, current_depth)
            
            current_depth += 1

        end_time = time.time()
        move_time = end_time - start_time
        self.total_time += move_time
        self.max_time = max(self.max_time, move_time)
        self.move_count += 1
        
        # Update move history and learning
        if best_move:
            self.move_history.append(best_move)
            if len(self.move_history) > 10:
                self.move_history.pop(0)
            # Update learning parameters
            self.update_learning(board, best_move, best_score)
        
        return best_move

    def recognize_pattern(self, board, color):
        score = 0
        opponent = 'white' if color == 'black' else 'black'
        
        # Check corner traps
        for trap in self.patterns['corner_trap']:
            if all(board[r][c] == opponent for r, c in trap):
                score -= 50  # Heavy penalty for corner traps
        
        # Check edge traps
        for trap in self.patterns['edge_trap']:
            if all(board[r][c] == opponent for r, c in trap):
                score -= 30  # Penalty for edge traps
        
        # Check diagonal traps
        for trap in self.patterns['diagonal_trap']:
            if all(board[r][c] == opponent for r, c in trap):
                score -= 20  # Penalty for diagonal traps
        
        # Check wedges
        for wedge in self.patterns['wedge']:
            if all(board[r][c] == opponent for r, c in wedge):
                score -= 40  # Heavy penalty for wedges
        
        # Check bridges
        for bridge in self.patterns['bridge']:
            if all(board[r][c] == opponent for r, c in bridge):
                score -= 25  # Penalty for bridges
        
        # Check walls
        for wall in self.patterns['wall']:
            if all(board[r][c] == opponent for r, c in wall):
                score -= 35  # Penalty for walls
        
        # Check for X-patterns (dangerous diagonal patterns)
        x_patterns = [
            [(1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, 6)],
            [(1, 6), (2, 5), (3, 4), (4, 3), (5, 2), (6, 1)]
        ]
        for pattern in x_patterns:
            if all(board[r][c] == opponent for r, c in pattern):
                score -= 45  # Heavy penalty for X-patterns
        
        # Check for C-patterns
        c_patterns = [
            [(0, 1), (0, 2), (1, 0), (1, 1), (1, 2)],
            [(0, 5), (0, 6), (1, 5), (1, 6), (1, 7)],
            [(6, 0), (6, 1), (7, 1), (7, 2), (6, 2)],
            [(6, 5), (6, 6), (7, 5), (7, 6), (6, 7)]
        ]
        for pattern in c_patterns:
            if all(board[r][c] == opponent for r, c in pattern):
                score -= 55  # Very heavy penalty for C-patterns
        
        return score

    def evaluate_move_quality(self, move, board, color):
        score = 0
        row, col = move
        
        # Basic position score
        if self.is_corner(move):
            score += 100
        elif self.is_edge(move):
            score += 20
        
        # Mobility score
        flips = self.get_flips(board, row, col, color)
        score += len(flips) * 2
        
        # Pattern recognition score
        new_board = self.make_move(board, row, col, color)
        score += self.recognize_pattern(new_board, color)
        
        # Stability score
        if self.is_stable_disc(new_board, row, col, color):
            score += 15
        
        # Potential mobility score
        potential_moves = self.get_valid_moves(new_board, color)
        score += len(potential_moves) * 3
        
        # Opponent's potential mobility
        opponent = 'white' if color == 'black' else 'black'
        opponent_moves = self.get_valid_moves(new_board, opponent)
        score -= len(opponent_moves) * 3
        
        # Corner adjacency score
        if self.is_adjacent_to_corner(move):
            score -= 30  # Penalty for moves adjacent to corners
        
        # Edge adjacency score
        if self.is_adjacent_to_edge(move):
            score += 10  # Bonus for moves adjacent to edges
        
        # Cache the result
        self.move_cache[move] = score
        return score

    def sort_moves_advanced(self, moves, board, color, depth):
        """Enhanced move sorting with history heuristic, killer moves, and move quality."""
        if not moves:
            return []
            
        move_scores = []
        for move in moves:
            score = 0
            
            # History heuristic
            history_score = self.history_table.get((move[0], move[1]), 0)
            score += history_score
            
            # Killer moves
            if move == self.killer_moves[depth][0]:
                score += 10000
            elif move == self.killer_moves[depth][1]:
                score += 9000
            
            # Basic move quality
            score += self.evaluate_move_quality(move, board, color)
            
            # Corner bonus
            if self.is_corner(move):
                score += 20000
            
            # Edge bonus
            if self.is_edge(move):
                score += 5000
            
            # Pattern-based penalties
            if self.is_dangerous_pattern(move, board, color):
                score -= 15000
            
            move_scores.append((move, score))
        
        # Sort moves by score
        sorted_moves = [move for move, _ in sorted(move_scores, key=lambda x: x[1], reverse=True)]
        
        return sorted_moves

    def is_adjacent_to_corner(self, move):
        """Check if a move is adjacent to a corner."""
        corners = [(0, 0), (0, 7), (7, 0), (7, 7)]
        for corner in corners:
            if abs(move[0] - corner[0]) <= 1 and abs(move[1] - corner[1]) <= 1:
                return True
        return False

    def is_adjacent_to_edge(self, move):
        """Check if a move is adjacent to an edge."""
        return (move[0] in [1, 6] and 0 <= move[1] <= 7) or (move[1] in [1, 6] and 0 <= move[0] <= 7)

    def is_dangerous_pattern(self, move, board, color):
        """Check if a move creates or is part of a dangerous pattern."""
        new_board = self.make_move(board, move[0], move[1], color)
        
        # Check if move creates a corner trap
        for trap in self.patterns['corner_trap']:
            if all(new_board[r][c] == color for r, c in trap):
                return True
        
        # Check if move creates an edge trap
        for trap in self.patterns['edge_trap']:
            if all(new_board[r][c] == color for r, c in trap):
                return True
        
        # Check if move creates a diagonal trap
        for trap in self.patterns['diagonal_trap']:
            if all(new_board[r][c] == color for r, c in trap):
                return True
        
        # Check if move creates a wedge
        for wedge in self.patterns['wedge']:
            if all(new_board[r][c] == color for r, c in wedge):
                return True
        
        return False

    def is_opening(self, board):
        piece_count = sum(1 for row in board for cell in row if cell is not None)
        return piece_count <= 10

    def is_corner(self, move):
        return move in [(0, 0), (0, 7), (7, 0), (7, 7)]

    def is_edge(self, move):
        return move[0] in [0, 7] or move[1] in [0, 7]

    def get_valid_moves(self, board, color):
        moves = []
        for r in range(8):
            for c in range(8):
                if self.is_valid_move(board, r, c, color):
                    moves.append((r, c))
        return moves

    def is_valid_move(self, board, row, col, color):
        if board[row][col] is not None:
            return False
        directions = [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]
        opponent = 'white' if color == 'black' else 'black'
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

    def make_move(self, board, row, col, color):
        new_board = [row[:] for row in board]
        flips = self.get_flips(new_board, row, col, color)
        new_board[row][col] = color
        for r, c in flips:
            new_board[r][c] = color
        return new_board

    def get_flips(self, board, row, col, color):
        flips = []
        directions = [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]
        opponent = 'white' if color == 'black' else 'black'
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

    def is_stable_disc(self, board, row, col, color):
        directions = [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]
        
        for dx, dy in directions:
            x, y = row + dx, col + dy
            is_stable_in_direction = True
            
            # Limiter le nombre d'itérations pour éviter une boucle infinie
            max_steps = 7  # Maximum de cases à vérifier dans une direction
            steps = 0
            
            while 0 <= x < 8 and 0 <= y < 8 and steps < max_steps:
                if board[x][y] != color:
                    is_stable_in_direction = False
                    break
                x += dx
                y += dy
                steps += 1
            
            if is_stable_in_direction:
                return True
        
        return False

    def get_stats(self):
        avg_time = self.total_time / self.move_count if self.move_count > 0 else 0
        return avg_time, self.max_time

    def should_enter_defensive_mode(self, board, color):
        """Determine if we should enter defensive mode based on board state."""
        opponent = 'white' if color == 'black' else 'black'
        
        # Count pieces
        my_pieces = sum(1 for row in board for cell in row if cell == color)
        opp_pieces = sum(1 for row in board for cell in row if cell == opponent)
        total_pieces = my_pieces + opp_pieces
        
        # Calculate piece ratio
        piece_ratio = my_pieces / total_pieces if total_pieces > 0 else 0.5
        
        # Check corner control
        corners = [(0, 0), (0, 7), (7, 0), (7, 7)]
        my_corners = sum(1 for r, c in corners if board[r][c] == color)
        opp_corners = sum(1 for r, c in corners if board[r][c] == opponent)
        
        # Check mobility
        my_moves = len(self.get_valid_moves(board, color))
        opp_moves = len(self.get_valid_moves(board, opponent))
        
        # Enter defensive mode if:
        # 1. We're ahead in pieces but opponent has more corners
        # 2. Opponent has significantly more mobility
        # 3. We're in endgame and ahead
        if (piece_ratio > 0.5 and opp_corners > my_corners) or \
           (opp_moves > my_moves * 2) or \
           (total_pieces > 50 and piece_ratio > 0.5):
            return True
        
        return False

    def evaluate_board_advanced(self, board, color):
        """Enhanced board evaluation with defensive mode support."""
        # Check if we should enter defensive mode
        self.defensive_mode = self.should_enter_defensive_mode(board, color)
        
        # Use defensive weights if in defensive mode
        weights = self.defensive_weights if self.defensive_mode else self.weights
        
        score = 0
        opponent = 'white' if color == 'black' else 'black'
        
        # Count pieces and calculate game phase
        my_pieces = 0
        opp_pieces = 0
        for r in range(8):
            for c in range(8):
                if board[r][c] == color:
                    my_pieces += 1
                elif board[r][c] == opponent:
                    opp_pieces += 1
        
        total_pieces = my_pieces + opp_pieces
        game_phase = min(1.0, total_pieces / 64.0)  # 0.0 = opening, 1.0 = endgame
        
        # Position evaluation with dynamic weights
        position_weights = self.get_dynamic_weights(board)
        for r in range(8):
            for c in range(8):
                cell = board[r][c]
                if cell == color:
                    score += position_weights[r][c]
                elif cell == opponent:
                    score -= position_weights[r][c]
        
        # Strategic evaluations with enhanced dynamic weights
        corner_weight = weights['corner'] * (1.0 + game_phase * 2)  # Double corner importance in endgame
        edge_weight = weights['edge'] * (1.0 - game_phase * 0.3)    # Less reduction in edge importance
        mobility_weight = weights['mobility'] * (1.0 - game_phase * 0.5)  # Less reduction in mobility
        stability_weight = weights['stability'] * (1.0 + game_phase * 1.5)  # 50% more stability importance
        parity_weight = weights['parity'] * (1.0 + game_phase * 3)  # Triple parity importance
        
        # Add strategic evaluations with enhanced scoring
        score += self.evaluate_corners(board, color) * corner_weight * 1.5  # 50% more corner importance
        score += self.evaluate_edges(board, color) * edge_weight * 1.2      # 20% more edge importance
        score += self.evaluate_mobility(board, color) * mobility_weight * 1.3  # 30% more mobility importance
        score += self.evaluate_stability(board, color) * stability_weight * 1.4  # 40% more stability importance
        score += self.evaluate_parity(board, color) * parity_weight * 1.5    # 50% more parity importance
        
        # Add new evaluation components
        score += self.evaluate_corner_control(board, color) * corner_weight
        score += self.evaluate_mobility_control(board, color) * mobility_weight
        score += self.evaluate_stability_control(board, color) * stability_weight
        
        # Pattern recognition with dynamic weights
        pattern_score = self.evaluate_patterns_with_learning(board, color)
        score += pattern_score * (1.0 - game_phase * 0.3)  # Less reduction in pattern importance
        
        return score

    def evaluate_corner_control(self, board, color):
        """Evaluate corner control and potential corner access."""
        score = 0
        corners = [(0,0), (0,7), (7,0), (7,7)]
        opponent = self.get_opponent(color)
        
        for r, c in corners:
            if board[r][c] == color:
                score += 100
            elif board[r][c] is None:
                # Check if we can take the corner
                if self.is_valid_move(board, r, c, color):
                    score += 50
                # Check if opponent can take the corner
                elif self.is_valid_move(board, r, c, opponent):
                    score -= 50
                    
        return score

    def evaluate_mobility_control(self, board, color):
        """Evaluate current and potential mobility."""
        score = 0
        opponent = self.get_opponent(color)
        
        # Count current mobility
        my_moves = len(self.get_valid_moves(board, color))
        opp_moves = len(self.get_valid_moves(board, opponent))
        
        # Count potential mobility
        my_potential = self.evaluate_potential_mobility(board, color)
        opp_potential = self.evaluate_potential_mobility(board, opponent)
        
        # Weight current mobility more heavily
        score += (my_moves - opp_moves) * 15
        score += (my_potential - opp_potential) * 5
        
        return score

    def evaluate_stability_control(self, board, color):
        """Evaluate disc stability and position control."""
        score = 0
        
        # Count stable discs
        for r in range(8):
            for c in range(8):
                if board[r][c] == color:
                    if self.is_stable_disc(board, r, c, color):
                        score += 25  # Increased from 20
                    elif self.is_semi_stable_disc(board, r, c, color):
                        score += 15  # Increased from 10
                        
        # Evaluate edge stability
        for r in [0, 7]:
            for c in range(8):
                if board[r][c] == color:
                    score += 10
        for c in [0, 7]:
            for r in range(8):
                if board[r][c] == color:
                    score += 10
                    
        return score

    def is_semi_stable_disc(self, board, row, col, color):
        """Check if a disc is semi-stable (stable in most directions)."""
        directions = [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]
        stable_directions = 0
        
        for dx, dy in directions:
            if self.is_stable_in_direction(board, row, col, dx, dy, color):
                stable_directions += 1
                
        # Consider semi-stable if stable in at least 5 directions
        return stable_directions >= 5

    def update_learning(self, board, move, outcome):
        """Update learning parameters based on game outcome."""
        # Update position history
        position_key = self.hash_position(board)
        if position_key not in self.position_history:
            self.position_history[position_key] = []
        self.position_history[position_key].append((move, outcome))
        
        # Update move quality
        move_key = (position_key, move)
        if move_key not in self.move_quality_history:
            self.move_quality_history[move_key] = {'wins': 0, 'losses': 0, 'draws': 0}
        
        if outcome > 0:
            self.move_quality_history[move_key]['wins'] += 1
        elif outcome < 0:
            self.move_quality_history[move_key]['losses'] += 1
        else:
            self.move_quality_history[move_key]['draws'] += 1
        
        # Update pattern recognition
        self.update_pattern_recognition(board, move, outcome)
        
        # Adjust weights based on outcome
        self.adjust_weights(outcome)

    def update_pattern_recognition(self, board, move, outcome):
        """Update pattern recognition based on game outcome."""
        # Check for patterns in the current position
        for pattern_type, patterns in self.patterns.items():
            for pattern in patterns:
                if self.matches_pattern(board, pattern):
                    if outcome > 0:
                        self.successful_patterns.add((pattern_type, pattern))
                    else:
                        self.failed_patterns.add((pattern_type, pattern))

    def matches_pattern(self, board, pattern):
        """Check if the board matches a specific pattern."""
        for r, c in pattern:
            if board[r][c] is None:
                return False
        return True

    def adjust_weights(self, outcome):
        """Adjust evaluation weights based on game outcome."""
        if outcome > 0:
            # Increase weights for successful strategies
            self.weights['corner'] *= (1 + self.learning_rate)
            self.weights['stability'] *= (1 + self.learning_rate)
        elif outcome < 0:
            # Decrease weights for failed strategies
            self.weights['mobility'] *= (1 - self.learning_rate)
            self.weights['parity'] *= (1 - self.learning_rate)

    def evaluate_patterns_with_learning(self, board, color):
        """Evaluate patterns with learning from previous games."""
        score = 0
        opponent = 'white' if color == 'black' else 'black'
        
        # Check for learned successful patterns
        for pattern_type, pattern in self.successful_patterns:
            if self.matches_pattern(board, pattern):
                score += 30  # Bonus for successful patterns
        
        # Check for learned failed patterns
        for pattern_type, pattern in self.failed_patterns:
            if self.matches_pattern(board, pattern):
                score -= 30  # Penalty for failed patterns
        
        # Check for advanced traps
        for pattern in self.patterns['advanced_traps']:
            if all(board[r][c] == opponent for r, c in pattern):
                score -= 40  # Heavy penalty for advanced traps
        
        # Check for winning patterns
        for pattern in self.patterns['winning_patterns']:
            if all(board[r][c] == color for r, c in pattern):
                score += 50  # Bonus for winning patterns
        
        return score

def run_game(hard_ai_color='black'):
    game = OthelloGame()
    hard_ai = HardAI()
    minimax_ai = MinimaxAI(depth=4)
    
    move_count = 0
    while not game.is_game_over():
        current_color = game.current_player
        if current_color == hard_ai_color:
            move = hard_ai.get_best_move(game.board, current_color)
        else:
            move = minimax_ai.get_best_move(game.board, current_color)
        
        if move:
            row, col = move
            game.make_move(row, col)
        
        move_count += 1
        if move_count >= 10:  # Limiter à 10 coups pour le test
            break
    
    scores = game.get_score()
    avg_time, max_time = hard_ai.get_stats()
    print(f"Scores finaux - Noir: {scores['black']}, Blanc: {scores['white']}")
    if scores['black'] > scores['white']:
        print("Noir gagne!")
    elif scores['white'] > scores['black']:
        print("Blanc gagne!")
    else:
        print("Match nul!")
    print(f"Temps de réflexion moyen de l'IA: {avg_time:.3f} secondes")
    print(f"Temps de réflexion maximum de l'IA: {max_time:.3f} secondes")
    return scores['black'], scores['white']

def run_multiple_ai_tournament(num_games=50):
    print("Démarrage du tournoi entre notre IA hard et plusieurs IA Minimax...")
    hard_wins = 0
    minimax_wins = 0
    draws = 0
    
    for i in range(num_games):
        print(f"\nPartie {i+1}/{num_games}")
        # Alterner les couleurs pour plus d'équité
        hard_ai_color = 'black' if i % 2 == 0 else 'white'
        print(f"Notre IA hard joue {hard_ai_color}")
        
        # Utiliser une profondeur différente pour chaque partie
        depth = 3 + (i % 3)  # Profondeur entre 3 et 5
        minimax_ai = MinimaxAI(depth=depth)
        
        black_count, white_count = run_game(hard_ai_color)
        
        print(f"Score final - Noir: {black_count}, Blanc: {white_count}")
        
        if black_count > white_count:
            winner = "Noir"
            if hard_ai_color == 'black':
                hard_wins += 1
            else:
                minimax_wins += 1
        elif white_count > black_count:
            winner = "Blanc"
            if hard_ai_color == 'white':
                hard_wins += 1
            else:
                minimax_wins += 1
        else:
            winner = "Match nul"
            draws += 1
        
        print(f"Vainqueur: {winner}")
    
    print("\nRésultats du tournoi:")
    print(f"Victoires de notre IA hard: {hard_wins}")
    print(f"Victoires de l'IA Minimax: {minimax_wins}")
    print(f"Matchs nuls: {draws}")
    print(f"Taux de victoire de notre IA: {(hard_wins/num_games)*100:.1f}%")

if __name__ == "__main__":
    run_multiple_ai_tournament(10) 
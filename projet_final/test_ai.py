import numpy as np
import random
import time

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
        # Ajout des ouvertures connues
        self.openings = {
            'initial': [(2, 3), (3, 2), (5, 4), (4, 5)],
            'corner_attack': [(0, 2), (2, 0), (5, 0), (7, 2), (0, 5), (2, 7), (5, 7), (7, 5)],
            'edge_control': [(0, 3), (0, 4), (3, 0), (4, 0), (3, 7), (4, 7), (7, 3), (7, 4)]
        }

    def is_opening(self, board):
        piece_count = sum(1 for row in board for cell in row if cell is not None)
        return piece_count <= 10

    def get_opening_move(self, board, color):
        valid_moves = self.get_valid_moves(board, color)
        if not valid_moves:
            return None

        # Prioriser les coins
        for move in valid_moves:
            if self.is_corner(move):
                return move

        # Ensuite les attaques de coins
        for move in valid_moves:
            if move in self.openings['corner_attack']:
                return move

        # Puis le contrôle des bords
        for move in valid_moves:
            if move in self.openings['edge_control']:
                return move

        # Enfin les coups d'ouverture standards
        for move in valid_moves:
            if move in self.openings['initial']:
                return move

        return valid_moves[0]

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

    def get_best_move(self, board, color):
        start_time = time.time()
        
        # Vérifier si on est en ouverture
        if self.is_opening(board):
            move = self.get_opening_move(board, color)
            if move:
                end_time = time.time()
                self.total_time += (end_time - start_time)
                self.move_count += 1
                return move

        tt = TranspositionTable()
        zobrist = Zobrist()
        moves = self.get_valid_moves(board, color)
        if not moves:
            return None

        empty_count = sum(cell is None for row in board for cell in row)
        piece_count = sum(1 for row in board for cell in row if cell is not None)
        mobility = len(moves)

        # Profondeur adaptative réduite
        if empty_count <= 12:
            max_depth = min(empty_count, 6)
        elif piece_count > 50:
            max_depth = 6
        elif mobility <= 5:
            max_depth = 5
        else:
            max_depth = 4

        sorted_moves = self.sort_moves(moves, board, color)
        best_move = None
        best_score = float('-inf')

        for move in sorted_moves:
            new_board = self.make_move(board, move[0], move[1], color)
            hash_value = zobrist.hash_board(new_board)
            score = -self.negascout(new_board, max_depth - 1, float('-inf'), float('inf'),
                                   'white' if color == 'black' else 'black', tt, zobrist, hash_value)
            if score > best_score:
                best_score = score
                best_move = move

        end_time = time.time()
        move_time = end_time - start_time
        self.total_time += move_time
        self.max_time = max(self.max_time, move_time)
        self.move_count += 1
        return best_move

    def sort_moves(self, moves, board, color):
        return sorted(moves, key=lambda move: (
            self.is_corner(move) * 100 +
            self.is_edge(move) * 20 +
            len(self.get_flips(board, move[0], move[1], color))
        ), reverse=True)

    def negascout(self, board, depth, alpha, beta, color, tt, zobrist, hash_value):
        if depth == 0 or self.is_terminal(board):
            return self.evaluate_board_advanced(board, color)
        moves = self.get_valid_moves(board, color)
        if not moves:
            opp_moves = self.get_valid_moves(board, 'white' if color == 'black' else 'black')
            if not opp_moves:
                return self.evaluate_board_advanced(board, color)
            return -self.negascout(board, depth-1, -beta, -alpha, 'white' if color == 'black' else 'black', tt, zobrist, hash_value)
        b = beta
        for i, move in enumerate(self.sort_moves(moves, board, color)):
            new_board = self.make_move(board, move[0], move[1], color)
            new_hash = zobrist.update_hash(hash_value, move[0], move[1], None, color)
            score = -self.negascout(new_board, depth-1, -b, -alpha, 'white' if color == 'black' else 'black', tt, zobrist, new_hash)
            if alpha < score < beta and i > 0:
                # Recherche principale
                score = -self.negascout(new_board, depth-1, -beta, -score, 'white' if color == 'black' else 'black', tt, zobrist, new_hash)
            alpha = max(alpha, score)
            if alpha >= beta:
                break
            b = alpha + 1
        return alpha

    def is_terminal(self, board):
        # Fin de partie si plus de coups valides pour les deux joueurs
        return (not self.get_valid_moves(board, 'black')) and (not self.get_valid_moves(board, 'white'))

    def evaluate_board_advanced(self, board, color):
        weights = self.get_dynamic_weights(board)
        score = 0

        # Position evaluation with dynamic weights
        for r in range(8):
            for c in range(8):
                cell = board[r][c]
                if cell == color:
                    score += weights[r][c]
                elif cell == ('white' if color == 'black' else 'black'):
                    score -= weights[r][c]

        # Add strategic evaluations with reduced weights
        score += self.evaluate_corners(board, color) * self.weights['corner']
        score += self.evaluate_edges(board, color) * self.weights['edge']
        score += self.evaluate_mobility(board, color) * self.weights['mobility']
        score += self.evaluate_stability(board, color) * self.weights['stability']
        score += self.evaluate_parity(board, color) * self.weights['parity']

        return score

    def evaluate_corners(self, board, color):
        corners = [(0,0), (0,7), (7,0), (7,7)]
        score = 0
        
        for r, c in corners:
            if board[r][c] == color:
                score += 1
                score += self.evaluate_corner_adjacent_edges(board, r, c, color) * 0.5
            elif board[r][c] == ('white' if color == 'black' else 'black'):
                score -= 1
        
        return score

    def evaluate_corner_adjacent_edges(self, board, corner_row, corner_col, color):
        score = 0
        opponent = 'white' if color == 'black' else 'black'
        
        # Check horizontal edge
        for c in range(1, 7):
            if corner_row == 0:
                if board[0][c] == color:
                    score += 1
                elif board[0][c] == opponent:
                    score -= 1
            else:
                if board[7][c] == color:
                    score += 1
                elif board[7][c] == opponent:
                    score -= 1
        
        # Check vertical edge
        for r in range(1, 7):
            if corner_col == 0:
                if board[r][0] == color:
                    score += 1
                elif board[r][0] == opponent:
                    score -= 1
            else:
                if board[r][7] == color:
                    score += 1
                elif board[r][7] == opponent:
                    score -= 1
        
        return score

    def evaluate_edges(self, board, color):
        score = 0
        opponent = 'white' if color == 'black' else 'black'
        
        for i in range(1, 7):
            # Top edge
            if board[0][i] == color:
                score += 1
            elif board[0][i] == opponent:
                score -= 1
            
            # Bottom edge
            if board[7][i] == color:
                score += 1
            elif board[7][i] == opponent:
                score -= 1
            
            # Left edge
            if board[i][0] == color:
                score += 1
            elif board[i][0] == opponent:
                score -= 1
            
            # Right edge
            if board[i][7] == color:
                score += 1
            elif board[i][7] == opponent:
                score -= 1
        
        return score

    def evaluate_mobility(self, board, color):
        my_moves = len(self.get_valid_moves(board, color))
        opp_moves = len(self.get_valid_moves(board, 'white' if color == 'black' else 'black'))
        
        score = my_moves - opp_moves
        score -= self.count_dangerous_moves(board, color) * 2
        
        return score

    def count_dangerous_moves(self, board, color):
        dangerous_count = 0
        moves = self.get_valid_moves(board, color)
        corners = [(0,0), (0,7), (7,0), (7,7)]
        
        for move in moves:
            for corner_row, corner_col in corners:
                if self.is_dangerous_move(board, move, corner_row, corner_col):
                    dangerous_count += 1
                    break
        
        return dangerous_count

    def is_dangerous_move(self, board, move, corner_row, corner_col):
        row_diff = abs(move[0] - corner_row)
        col_diff = abs(move[1] - corner_col)
        
        if row_diff <= 1 and col_diff <= 1:
            if board[corner_row][corner_col] is None:
                return True
        
        return False

    def evaluate_stability(self, board, color):
        stability = 0
        opponent = 'white' if color == 'black' else 'black'
        
        for r in range(8):
            for c in range(8):
                if board[r][c] == color:
                    if self.is_stable_disc(board, r, c, color):
                        stability += 1
                elif board[r][c] == opponent:
                    if self.is_stable_disc(board, r, c, opponent):
                        stability -= 1
        
        return stability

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

    def evaluate_parity(self, board, color):
        total_discs = sum(1 for row in board for cell in row if cell is not None)
        my_discs = sum(1 for row in board for cell in row if cell == color)
        opp_discs = sum(1 for row in board for cell in row if cell == ('white' if color == 'black' else 'black'))
        
        if total_discs > 50:
            return my_discs - opp_discs
        
        return opp_discs - my_discs

    def get_dynamic_weights(self, board):
        # Opening game weights (simplifiés)
        opening = [
            [80, -15, 8, 4, 4, 8, -15, 80],
            [-15, -40, -2, -2, -2, -2, -40, -15],
            [8, -2, 1, 1, 1, 1, -2, 8],
            [4, -2, 1, 1, 1, 1, -2, 4],
            [4, -2, 1, 1, 1, 1, -2, 4],
            [8, -2, 1, 1, 1, 1, -2, 8],
            [-15, -40, -2, -2, -2, -2, -40, -15],
            [80, -15, 8, 4, 4, 8, -15, 80]
        ]

        # Endgame weights (simplifiés)
        endgame = [
            [100, -20, 10, 5, 5, 10, -20, 100],
            [-20, -50, -3, -3, -3, -3, -50, -20],
            [10, -3, 2, 2, 2, 2, -3, 10],
            [5, -3, 2, 2, 2, 2, -3, 5],
            [5, -3, 2, 2, 2, 2, -3, 5],
            [10, -3, 2, 2, 2, 2, -3, 10],
            [-20, -50, -3, -3, -3, -3, -50, -20],
            [100, -20, 10, 5, 5, 10, -20, 100]
        ]

        count = sum(1 for row in board for cell in row if cell is not None)
        alpha = max(0, min(1, (count - 20) / (58 - 20)))
        
        weights = []
        for r in range(8):
            weights.append([])
            for c in range(8):
                weights[r].append(opening[r][c] * (1 - alpha) + endgame[r][c] * alpha)
        
        return weights

    def get_stats(self):
        avg_time = self.total_time / self.move_count if self.move_count > 0 else 0
        return avg_time, self.max_time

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

def run_multiple_ai_tournament(num_games=10):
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
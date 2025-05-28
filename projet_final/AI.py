import random
import copy

class Zobrist:
    def __init__(self):
        self.table = [[[self.rand32(), self.rand32()] for _ in range(8)] for _ in range(8)]

    def rand32(self):
        return random.getrandbits(32)

    def hash_board(self, board):
        hash_val = 0
        for r in range(8):
            for c in range(8):
                if board[r][c] == 'black':
                    hash_val ^= self.table[r][c][0]
                elif board[r][c] == 'white':
                    hash_val ^= self.table[r][c][1]
        return hash_val


class TranspositionTable:
    def __init__(self):
        self.table = {}

    def get(self, hash_val, depth, alpha, beta):
        entry = self.table.get(hash_val)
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

    def set(self, hash_val, score, depth, flag):
        self.table[hash_val] = {'score': score, 'depth': depth, 'flag': flag}


class OthelloAI:
    def __init__(self, board, current_player):
        self.board = board
        self.current_player = current_player

    def get_hard_ai_move(self):
        tt = TranspositionTable()
        zobrist = Zobrist()

        valid_moves = self.get_valid_moves_for_board(self.board, self.current_player)
        if not valid_moves:
            return None

        piece_count = sum(cell is not None for row in self.board for cell in row)
        mobility = len(valid_moves)
        max_depth = 3  # Lowered for speed
        if piece_count > 50:
            max_depth = 4
        elif mobility <= 5:
            max_depth = 4
        elif piece_count < 20:
            max_depth = 3

        best_move = None
        best_score = float('-inf')

        for move in valid_moves:
            new_board = self.make_move_on_board_cloned(self.board, move[0], move[1], self.current_player)
            hash_val = zobrist.hash_board(new_board)
            score = -self.minimax_with_tt(
                new_board, max_depth - 1, float('-inf'), float('inf'),
                self.get_opponent(self.current_player), tt, zobrist, hash_val
            )

            if score > best_score:
                best_score = score
                best_move = move

        return best_move

    def make_move_on_board_cloned(self, board, row, col, player):
        new_board = copy.deepcopy(board)
        pieces_to_flip = self.get_pieces_to_flip_for_board(new_board, row, col, player)
        new_board[row][col] = player
        for r, c in pieces_to_flip:
            new_board[r][c] = player
        return new_board

    def minimax_with_tt(self, board, depth, alpha, beta, player, tt, zobrist, hash_val):
        if depth == 0:
            return self.evaluate_board_advanced(board, player)

        cached = tt.get(hash_val, depth, alpha, beta)
        if cached is not None:
            return cached

        valid_moves = self.get_valid_moves_for_board(board, player)
        if not valid_moves:
            opp_moves = self.get_valid_moves_for_board(board, self.get_opponent(player))
            if not opp_moves:
                return self.evaluate_board_advanced(board, player)
            return -self.minimax_with_tt(board, depth - 1, -beta, -alpha, self.get_opponent(player), tt, zobrist, hash_val)

        value = float('-inf')
        for move in valid_moves:
            new_board = self.make_move_on_board_cloned(board, move[0], move[1], player)
            new_hash = zobrist.hash_board(new_board)
            score = -self.minimax_with_tt(new_board, depth - 1, -beta, -alpha, self.get_opponent(player), tt, zobrist, new_hash)
            value = max(value, score)
            alpha = max(alpha, score)
            if alpha >= beta:
                break

        flag = 'EXACT'
        if value <= alpha:
            flag = 'UPPERBOUND'
        elif value >= beta:
            flag = 'LOWERBOUND'
        tt.set(hash_val, value, depth, flag)
        return value

    def evaluate_board_advanced(self, board, player):
        weights = self.get_dynamic_weights(board)
        score = 0

        for r in range(8):
            for c in range(8):
                cell = board[r][c]
                if cell == player:
                    score += weights[r][c]
                elif cell == self.get_opponent(player):
                    score -= weights[r][c]

        my_moves = len(self.get_valid_moves_for_board(board, player))
        opp_moves = len(self.get_valid_moves_for_board(board, self.get_opponent(player)))
        score += (my_moves - opp_moves) * 10

        for r, c in [(0, 0), (0, 7), (7, 0), (7, 7)]:
            if board[r][c] == player:
                score += 25
            elif board[r][c] == self.get_opponent(player):
                score -= 25

        score += self.evaluate_stability(board, player) * 5
        return score

    def evaluate_stability(self, board, player):
        stability = 0
        for r, c in [(0, 0), (0, 7), (7, 0), (7, 7)]:
            if board[r][c] == player:
                stability += 4
            elif board[r][c] == self.get_opponent(player):
                stability -= 4

        for i in range(8):
            for edge in [(0, i), (7, i), (i, 0), (i, 7)]:
                r, c = edge
                if board[r][c] == player:
                    stability += 2
                elif board[r][c] == self.get_opponent(player):
                    stability -= 2
        return stability

    def get_opponent(self, player):
        return 'white' if player == 'black' else 'black'

    def get_dynamic_weights(self, board):
        opening = [
            [100, -20, 10, 5, 5, 10, -20, 100],
            [-20, -50, -2, -2, -2, -2, -50, -20],
            [10, -2, -1, -1, -1, -1, -2, 10],
            [5, -2, -1, -1, -1, -1, -2, 5],
            [5, -2, -1, -1, -1, -1, -2, 5],
            [10, -2, -1, -1, -1, -1, -2, 10],
            [-20, -50, -2, -2, -2, -2, -50, -20],
            [100, -20, 10, 5, 5, 10, -20, 100]
        ]
        endgame = [
            [120, -30, 12, 6, 6, 12, -30, 120],
            [-30, -60, -4, -4, -4, -4, -60, -30],
            [12, -4, 2, 2, 2, 2, -4, 12],
            [6, -4, 2, 3, 3, 2, -4, 6],
            [6, -4, 2, 3, 3, 2, -4, 6],
            [12, -4, 2, 2, 2, 2, -4, 12],
            [-30, -60, -4, -4, -4, -4, -60, -30],
            [120, -30, 12, 6, 6, 12, -30, 120]
        ]
        count = sum(cell is not None for row in board for cell in row)
        alpha = max(0, min(1, (count - 20) / (58 - 20)))

        weights = [[
            opening[r][c] * (1 - alpha) + endgame[r][c] * alpha
            for c in range(8)
        ] for r in range(8)]

        return weights

    def get_valid_moves_for_board(self, board, player):
        moves = []
        for r in range(8):
            for c in range(8):
                if board[r][c] is None and self.get_pieces_to_flip_for_board(board, r, c, player):
                    moves.append((r, c))
        return moves

    def get_pieces_to_flip_for_board(self, board, row, col, player):
        opponent = self.get_opponent(player)
        directions = [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]
        to_flip = []
        for dx, dy in directions:
            x, y = row + dx, col + dy
            flips = []
            while 0 <= x < 8 and 0 <= y < 8 and board[x][y] == opponent:
                flips.append((x, y))
                x += dx
                y += dy
            if 0 <= x < 8 and 0 <= y < 8 and board[x][y] == player and flips:
                to_flip.extend(flips)
        return to_flip

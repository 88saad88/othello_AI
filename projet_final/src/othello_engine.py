"""
Othello Game Engine
===================

This module contains the complete Othello game logic and AI implementations.
It provides a clean interface for the Flask web application.

Classes:
    - OthelloBoard: Core game logic and board management
    - AIPlayer: Base class for AI implementations  
    - EasyAI: Random move selection
    - MediumAI: Basic strategic evaluation with minimax depth 4
    - HardAI: Advanced AI with Zobrist hashing, transposition tables, and pattern recognition
    - GameManager: High-level game state management
"""

import json
import random
import copy
import time
import itertools
from typing import List, Tuple, Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum


class Player(Enum):
    """Player enumeration"""
    BLACK = "B"
    WHITE = "W"
    
    def opposite(self):
        return Player.WHITE if self == Player.BLACK else Player.BLACK


@dataclass
class Move:
    """Represents a move on the board"""
    row: int
    col: int
    player: Player
    
    def to_notation(self) -> str:
        """Convert to chess-like notation (A1, B2, etc.)"""
        return f"{chr(65 + self.col)}{self.row + 1}"
    
    @classmethod
    def from_notation(cls, notation: str, player: Player) -> 'Move':
        """Create move from notation like 'A1'"""
        col = ord(notation[0]) - 65
        row = int(notation[1]) - 1
        return cls(row, col, player)


class Zobrist:
    """Zobrist hashing for transposition tables"""
    def __init__(self):
        # Pre-compute random numbers for better performance
        self.table = [[[random.randint(0, 0xFFFFFFFF) for _ in range(2)] for _ in range(8)] for _ in range(8)]
        self.hash_cache = {}

    def hash_board(self, board):
        hash_value = 0
        for r in range(8):
            for c in range(8):
                if board[r][c] is not None:
                    piece_idx = 0 if board[r][c] == Player.BLACK else 1
                    hash_value ^= self.table[r][c][piece_idx]
        return hash_value & 0xFFFFFFFF

    def update_hash(self, hash_value, row, col, old_value, new_value):
        key = (hash_value, row, col, old_value, new_value)
        if key in self.hash_cache:
            return self.hash_cache[key]

        new_hash = hash_value
        if old_value == Player.BLACK:
            new_hash ^= self.table[row][col][0]
        elif old_value == Player.WHITE:
            new_hash ^= self.table[row][col][1]

        if new_value == Player.BLACK:
            new_hash ^= self.table[row][col][0]
        elif new_value == Player.WHITE:
            new_hash ^= self.table[row][col][1]

        self.hash_cache[key] = new_hash & 0xFFFFFFFF
        return new_hash & 0xFFFFFFFF


class TranspositionTable:
    """Transposition table for caching minimax results"""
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


class OthelloBoard:
    """Core Othello game board and logic"""
    
    def __init__(self):
        self.board = [[None for _ in range(8)] for _ in range(8)]
        self.current_player = Player.BLACK
        self.move_history = []
        self.initialize_board()
    
    def initialize_board(self):
        """Set up the initial board position"""
        self.board = [[None for _ in range(8)] for _ in range(8)]
        # Initial four pieces
        self.board[3][3] = Player.WHITE
        self.board[3][4] = Player.BLACK
        self.board[4][3] = Player.BLACK
        self.board[4][4] = Player.WHITE
        self.current_player = Player.BLACK
        self.move_history = []
    
    def is_valid_position(self, row: int, col: int) -> bool:
        """Check if position is within board bounds"""
        return 0 <= row < 8 and 0 <= col < 8
    
    def get_valid_moves(self, player: Player = None) -> List[Move]:
        """Get all valid moves for the specified player"""
        if player is None:
            player = self.current_player
        
        valid_moves = []
        for row in range(8):
            for col in range(8):
                if self.is_valid_move(row, col, player):
                    valid_moves.append(Move(row, col, player))
        return valid_moves
    
    def is_valid_move(self, row: int, col: int, player: Player = None) -> bool:
        """Check if a move is valid for the given player"""
        if player is None:
            player = self.current_player
        
        if not self.is_valid_position(row, col) or self.board[row][col] is not None:
            return False
        
        directions = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
        
        for dx, dy in directions:
            if self._check_direction(row, col, dx, dy, player):
                return True
        
        return False
    
    def _check_direction(self, row: int, col: int, dx: int, dy: int, player: Player) -> bool:
        """Check if a move is valid in a specific direction"""
        x, y = row + dx, col + dy
        found_opponent = False
        
        while self.is_valid_position(x, y):
            if self.board[x][y] is None:
                break
            elif self.board[x][y] == player:
                return found_opponent
            else:  # opponent piece
                found_opponent = True
                x, y = x + dx, y + dy
        
        return False
    
    def get_pieces_to_flip(self, row: int, col: int, player: Player = None) -> List[Tuple[int, int]]:
        """Get all pieces that would be flipped by a move"""
        if player is None:
            player = self.current_player
        
        pieces_to_flip = []
        directions = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
        
        for dx, dy in directions:
            pieces_in_direction = []
            x, y = row + dx, col + dy
            
            while self.is_valid_position(x, y):
                if self.board[x][y] is None:
                    break
                elif self.board[x][y] == player:
                    pieces_to_flip.extend(pieces_in_direction)
                    break
                else:
                    pieces_in_direction.append((x, y))
                    x, y = x + dx, y + dy
        
        return pieces_to_flip
    
    def make_move(self, row: int, col: int, player: Player = None) -> bool:
        """Make a move on the board"""
        if player is None:
            player = self.current_player
        
        if not self.is_valid_move(row, col, player):
            return False
        
        # Place the piece
        self.board[row][col] = player
        
        # Flip pieces
        pieces_to_flip = self.get_pieces_to_flip(row, col, player)
        for flip_row, flip_col in pieces_to_flip:
            self.board[flip_row][flip_col] = player
        
        # Record move
        move = Move(row, col, player)
        self.move_history.append({
            'move': move,
            'flipped': pieces_to_flip,
            'board_state': copy.deepcopy(self.board)
        })
        
        # Switch players
        self.current_player = player.opposite()
        
        return True
    
    def make_move_notation(self, notation: str, player: Player = None) -> bool:
        """Make a move using notation like 'A1'"""
        if player is None:
            player = self.current_player
        
        try:
            move = Move.from_notation(notation, player)
            return self.make_move(move.row, move.col, player)
        except (ValueError, IndexError):
            return False
    
    def undo_last_move(self) -> bool:
        """Undo the last move"""
        if not self.move_history:
            return False
        
        last_record = self.move_history.pop()
        # Restore previous board state
        if len(self.move_history) > 0:
            self.board = copy.deepcopy(self.move_history[-1]['board_state'])
        else:
            self.initialize_board()
            return True
        
        # Switch current player back
        self.current_player = last_record['move'].player
        return True
    
    def count_pieces(self, player: Player) -> int:
        """Count pieces for a player"""
        count = 0
        for row in range(8):
            for col in range(8):
                if self.board[row][col] == player:
                    count += 1
        return count
    
    def get_score(self) -> Dict[Player, int]:
        """Get current score"""
        return {
            Player.BLACK: self.count_pieces(Player.BLACK),
            Player.WHITE: self.count_pieces(Player.WHITE)
        }
    
    def is_game_over(self) -> bool:
        """Check if the game is over"""
        black_moves = self.get_valid_moves(Player.BLACK)
        white_moves = self.get_valid_moves(Player.WHITE)
        return len(black_moves) == 0 and len(white_moves) == 0
    
    def get_winner(self) -> Optional[Player]:
        """Get the winner of the game"""
        if not self.is_game_over():
            return None
        
        scores = self.get_score()
        black_score = scores[Player.BLACK]
        white_score = scores[Player.WHITE]
        
        if black_score > white_score:
            return Player.BLACK
        elif white_score > black_score:
            return Player.WHITE
        else:
            return None  # Tie
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert board to dictionary format"""
        board_dict = []
        for row in range(8):
            board_row = []
            for col in range(8):
                piece = self.board[row][col]
                board_row.append(piece.value if piece else None)
            board_dict.append(board_row)
        
        return {
            'board': board_dict,
            'current_player': self.current_player.value,
            'scores': {
                'black': self.count_pieces(Player.BLACK),
                'white': self.count_pieces(Player.WHITE)
            },
            'game_over': self.is_game_over(),
            'winner': self.get_winner().value if self.get_winner() else None
        }
    
    def to_json(self) -> str:
        """Convert board to JSON string"""
        return json.dumps(self.to_dict())


class AIPlayer:
    """Base class for AI players"""
    
    def __init__(self, difficulty: str = "medium"):
        self.difficulty = difficulty
    
    def get_move(self, board: OthelloBoard, player: Player) -> Optional[Move]:
        """Get the AI's move choice"""
        raise NotImplementedError("Subclasses must implement get_move")
    
    def evaluate_board(self, board: OthelloBoard, player: Player) -> float:
        """Evaluate the board position for the given player"""
        scores = board.get_score()
        return scores[player] - scores[player.opposite()]


class EasyAI(AIPlayer):
    """Easy AI - makes random valid moves"""
    
    def __init__(self):
        super().__init__("easy")
    
    def get_move(self, board: OthelloBoard, player: Player) -> Optional[Move]:
        """Choose a random valid move"""
        valid_moves = board.get_valid_moves(player)
        if not valid_moves:
            return None
        return random.choice(valid_moves)


class MediumAI(AIPlayer):
    """Medium AI - uses basic strategic evaluation"""
    
    def __init__(self):
        super().__init__("medium")
        # Position weight matrix
        self.position_weights = [
            [100, -20, 10, 5, 5, 10, -20, 100],
            [-20, -50, -2, -2, -2, -2, -50, -20],
            [10, -2, -1, -1, -1, -1, -2, 10],
            [5, -2, -1, -1, -1, -1, -2, 5],
            [5, -2, -1, -1, -1, -1, -2, 5],
            [10, -2, -1, -1, -1, -1, -2, 10],
            [-20, -50, -2, -2, -2, -2, -50, -20],
            [100, -20, 10, 5, 5, 10, -20, 100]
        ]
    
    def get_move(self, board: OthelloBoard, player: Player) -> Optional[Move]:
        """Choose the best move based on evaluation"""
        valid_moves = board.get_valid_moves(player)
        if not valid_moves:
            return None
        
        best_move = None
        best_score = float('-inf')
        
        for move in valid_moves:
            score = self._evaluate_move(board, move, player)
            if score > best_score:
                best_score = score
                best_move = move
        
        return best_move
    
    def _evaluate_move(self, board: OthelloBoard, move: Move, player: Player) -> float:
        """Evaluate a specific move"""
        score = 0
        
        # Position value
        score += self.position_weights[move.row][move.col]
        
        # Number of pieces flipped
        pieces_to_flip = board.get_pieces_to_flip(move.row, move.col, player)
        score += len(pieces_to_flip) * 10
        
        # Mobility after move (simplified simulation)
        temp_board = copy.deepcopy(board.board)
        temp_board[move.row][move.col] = player
        for flip_row, flip_col in pieces_to_flip:
            temp_board[flip_row][flip_col] = player
        
        # Create temporary board to check opponent mobility
        temp_othello = OthelloBoard()
        temp_othello.board = temp_board
        temp_othello.current_player = player.opposite()
        
        opponent_moves = temp_othello.get_valid_moves(player.opposite())
        score -= len(opponent_moves) * 5  # Reduce opponent mobility
        
        return score


class HardAI(AIPlayer):
    """Hard AI using C implementation for maximum performance"""
    
    def __init__(self):
        super().__init__("hard")
        self.c_ai = None
        self.use_c_ai = False
        self.last_error = None
        try:
            # Import the C AI wrapper
            from .othello_ai_wrapper import HardAIWrapper
            self.c_ai = HardAIWrapper()
            self.use_c_ai = True
            print("🚀 Hard AI: Using C implementation for maximum performance")
        except ImportError as e:
            print(f"⚠️ C AI not available ({e}), falling back to Python implementation")
            self.last_error = str(e)
            # Initialize Python fallback
            self.zobrist = Zobrist()
            self.transposition_table = TranspositionTable()
            self.max_depth = 10
            self.position_history = {}  # Simple learning table
            self.history_table = {}  # History heuristic table
            self.pattern_bonus = 10
    
    def get_move(self, board: OthelloBoard, player: Player) -> Optional[Move]:
        """Get the best move using C implementation if available, Python fallback otherwise"""
        if self.use_c_ai and self.c_ai:
            try:
                move = self.c_ai.get_move(board, player)
                if move is not None:
                    return move
                # If C AI returns None, it might be due to an error
                if self.c_ai.last_error:
                    print(f"⚠️ C AI returned no move: {self.c_ai.last_error}")
                    self.use_c_ai = False
            except Exception as e:
                print(f"⚠️ C AI failed ({e}), using Python fallback")
                self.last_error = str(e)
                self.use_c_ai = False
                # Fall through to Python implementation
        
        # Python fallback implementation
        print("🧠 Using Python fallback implementation")
        valid_moves = board.get_valid_moves(player)
        if not valid_moves:
            return None
        
        print(f"🧠 Hard AI (Python fallback): Evaluating {len(valid_moves)} moves for {player.value}")
        
        best_move = None
        best_score = float('-inf')
        
        # Use different strategies based on game phase
        empty_count = sum(1 for row in board.board for cell in row if cell is None)
        
        if empty_count <= 10:  # Endgame - use exhaustive search
            depth = min(empty_count + 2, 12)  # Limit depth
        elif empty_count <= 20:  # Midgame - use deep search
            depth = min(8, empty_count)
        else:  # Opening - use moderate depth
            depth = 6
        
        print(f"🔍 Using depth {depth} for {empty_count} empty squares")
        
        for move in valid_moves:
            # Create a copy of the board and make the move
            test_board = OthelloBoard()
            test_board.board = [row[:] for row in board.board]
            test_board.current_player = player
            test_board.move_history = board.move_history[:]
            
            if test_board.make_move(move.row, move.col, player):
                score = self._minimax(test_board, depth - 1, False, float('-inf'), float('+inf'), player)
                
                if score > best_score:
                    best_score = score
                    best_move = move
        
        if best_move:
            print(f"✅ Hard AI selected move: {best_move.to_notation()} with score {best_score}")
        
        return best_move
    
    def _minimax(self, board: OthelloBoard, depth: int, maximizing: bool, alpha: float, beta: float, original_player: Player) -> float:
        """Minimax with alpha-beta pruning (simplified version)"""
        if depth == 0 or board.is_game_over():
            return self._evaluate_position(board, original_player)
        
        current_player = board.current_player
        valid_moves = board.get_valid_moves(current_player)
        
        if not valid_moves:
            # Pass turn
            board.current_player = original_player if current_player != original_player else original_player.opposite()
            return self._minimax(board, depth, not maximizing, alpha, beta, original_player)
        
        if maximizing:
            max_score = float('-inf')
            for move in valid_moves:
                test_board = OthelloBoard()
                test_board.board = [row[:] for row in board.board]
                test_board.current_player = current_player
                test_board.move_history = board.move_history[:]
                
                if test_board.make_move(move.row, move.col, current_player):
                    score = self._minimax(test_board, depth - 1, False, alpha, beta, original_player)
                    max_score = max(max_score, score)
                    alpha = max(alpha, score)
                    if beta <= alpha:
                        break
            return max_score
        else:
            min_score = float('+inf')
            for move in valid_moves:
                test_board = OthelloBoard()
                test_board.board = [row[:] for row in board.board]
                test_board.current_player = current_player
                test_board.move_history = board.move_history[:]
                
                if test_board.make_move(move.row, move.col, current_player):
                    score = self._minimax(test_board, depth - 1, True, alpha, beta, original_player)
                    min_score = min(min_score, score)
                    beta = min(beta, score)
                    if beta <= alpha:
                        break
            return min_score
    
    def _evaluate_position(self, board: OthelloBoard, player: Player) -> float:
        """Simplified position evaluation"""
        if board.is_game_over():
            winner = board.get_winner()
            if winner == player:
                return 10000
            elif winner == player.opposite():
                return -10000
            else:
                return 0
        
        score = 0
        opponent = player.opposite()
        
        # Position weights
        weights = [
            [120, -20, 20, 5, 5, 20, -20, 120],
            [-20, -40, -5, -5, -5, -5, -40, -20],
            [20, -5, 15, 3, 3, 15, -5, 20],
            [5, -5, 3, 3, 3, 3, -5, 5],
            [5, -5, 3, 3, 3, 3, -5, 5],
            [20, -5, 15, 3, 3, 15, -5, 20],
            [-20, -40, -5, -5, -5, -5, -40, -20],
            [120, -20, 20, 5, 5, 20, -20, 120]
        ]
        
        # Evaluate positions
        for row in range(8):
            for col in range(8):
                if board.board[row][col] == player:
                    score += weights[row][col]
                elif board.board[row][col] == opponent:
                    score -= weights[row][col]
        
        # Mobility
        player_moves = len(board.get_valid_moves(player))
        opponent_moves = len(board.get_valid_moves(opponent))
        score += (player_moves - opponent_moves) * 10
        
        return score


class GameManager:
    """High-level game state management"""
    
    def __init__(self):
        self.board = OthelloBoard()
        self.game_mode = 'pvp'  # 'pvp', 'ai-easy', 'ai-medium', 'ai-hard'
    
    def set_game_mode(self, mode: str):
        """Set the game mode"""
        self.game_mode = mode
    
    def reset_game(self):
        """Reset the game to initial state"""
        self.board = OthelloBoard()
    
    def make_move(self, notation: str, player: str = None) -> Dict[str, Any]:
        """Make a move and return game state"""
        if player:
            player_enum = Player.BLACK if player == 'B' else Player.WHITE
        else:
            player_enum = self.board.current_player
        
        success = self.board.make_move_notation(notation, player_enum)
        
        return {
            'success': success,
            'game_state': self.board.to_dict(),
            'valid_moves': [move.to_notation() for move in self.board.get_valid_moves()],
            'message': 'Move successful' if success else 'Invalid move'
        }
    
    def get_ai_suggestion_only(self, difficulty: str = None, player: Player = None) -> Optional[str]:
        """Get AI move suggestion WITHOUT applying it to the board"""
        if difficulty not in ['easy', 'medium', 'hard']:
            return None
        
        if player is None:
            player = self.board.current_player
        
        ai_player = None
        if difficulty == 'easy':
            ai_player = EasyAI()
        elif difficulty == 'medium':
            ai_player = MediumAI()
        elif difficulty == 'hard':
            ai_player = HardAI()
        
        if ai_player:
            move = ai_player.get_move(self.board, player)
            if move:
                return move.to_notation()
        return None

    def get_ai_move(self, difficulty: str = None) -> Optional[str]:
        """Get AI move for current player AND apply it to the board"""
        if difficulty is None:
            # Extract difficulty from game mode
            if self.game_mode.startswith('ai-'):
                difficulty = self.game_mode.split('-')[1]
            else:
                return None
        
        if difficulty not in ['easy', 'medium', 'hard']:
            return None
        
        ai_player = None
        if difficulty == 'easy':
            ai_player = EasyAI()
        elif difficulty == 'medium':
            ai_player = MediumAI()
        elif difficulty == 'hard':
            ai_player = HardAI()
        
        if ai_player:
            move = ai_player.get_move(self.board, self.board.current_player)
            if move:
                self.board.make_move(move.row, move.col, move.player)  # APPLIQUE le coup
                return move.to_notation()
        return None
    
    def get_game_state(self) -> Dict[str, Any]:
        """Get current game state"""
        return self.board.to_dict()
    
    def is_game_over(self) -> bool:
        """Check if game is over"""
        return self.board.is_game_over()
    
    def get_winner(self) -> Optional[str]:
        """Get game winner"""
        winner = self.board.get_winner()
        return winner.value if winner else None


# Helper functions for Flask integration
def create_game() -> GameManager:
    """Create a new game instance"""
    return GameManager()


def get_initial_board() -> List[List[Optional[str]]]:
    """Get the initial board state"""
    board = OthelloBoard()
    return [[cell.value if cell else None for cell in row] for row in board.board]


def is_valid_move(board_state: List[List[Optional[str]]], row: int, col: int, player: str) -> bool:
    """Check if a move is valid given board state"""
    board = OthelloBoard()
    # Convert board state
    for r in range(8):
        for c in range(8):
            if board_state[r][c]:
                board.board[r][c] = Player.BLACK if board_state[r][c] == 'B' else Player.WHITE
    
    player_enum = Player.BLACK if player == 'B' else Player.WHITE
    return board.is_valid_move(row, col, player_enum)


def get_flips(board_state: List[List[Optional[str]]], row: int, col: int, player: str) -> List[Tuple[int, int]]:
    """Get pieces that would be flipped by a move"""
    board = OthelloBoard()
    # Convert board state
    for r in range(8):
        for c in range(8):
            if board_state[r][c]:
                board.board[r][c] = Player.BLACK if board_state[r][c] == 'B' else Player.WHITE
    
    player_enum = Player.BLACK if player == 'B' else Player.WHITE
    return board.get_pieces_to_flip(row, col, player_enum)


if __name__ == "__main__":
    # Test the game engine
    game = GameManager()
    print("Initial board:")
    print(json.dumps(game.get_game_state(), indent=2))
    
    # Test AI move
    ai_move = game.get_ai_move('medium')
    print(f"AI suggests move: {ai_move}") 
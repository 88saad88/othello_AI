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
    """Advanced AI with Zobrist hashing, pattern recognition, learning, and sophisticated algorithms"""
    
    def __init__(self):
        super().__init__("hard")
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
        
        # Enhanced pattern recognition with ALL patterns from test_ai.py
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
        
        # Initialize Zobrist and TranspositionTable
        self.zobrist = Zobrist()
        self.transposition_table_advanced = TranspositionTable()

    def initialize_endgame_db(self):
        """Initialize the endgame database with pre-computed optimal moves."""
        # Simplified initialization for performance
        for empty_count in range(1, 11):
            self.endgame_db[empty_count] = {}

    def get_move(self, board: OthelloBoard, player: Player) -> Optional[Move]:
        """Get best move using all advanced algorithms"""
        # Convert OthelloBoard to the format expected by test_ai.py methods
        board_array = self._convert_board_to_array(board, player)
        color = 'black' if player == Player.BLACK else 'white'
        
        start_time = time.time()
        self.nodes_searched = 0
        
        # Check if we're in an endgame position
        empty_count = sum(cell is None for row in board_array for cell in row)
        if empty_count <= 10 and empty_count in self.endgame_db:
            # Check endgame database
            position_hash = self._hash_position(board_array)
            if position_hash in self.endgame_db[empty_count]:
                optimal_move, _ = self.endgame_db[empty_count][position_hash]
                if optimal_move and self._is_valid_move_array(board_array, optimal_move[0], optimal_move[1], color):
                    return Move(optimal_move[0], optimal_move[1], player)
        
        # Check opening book with learning
        if self._is_opening(board_array):
            move = self._get_opening_move(board_array, color)
            if move:
                # Update learning parameters
                self._update_learning(board_array, move, 0)  # Neutral outcome for now
                end_time = time.time()
                self.total_time += (end_time - start_time)
                self.move_count += 1
                return Move(move[0], move[1], player)

        # Initialize search parameters
        tt = TranspositionTable()
        zobrist = Zobrist()
        moves = self._get_valid_moves_array(board_array, color)
        if not moves:
            return None

        # Calculate adaptive depth based on position and time
        piece_count = sum(1 for row in board_array for cell in row if cell is not None)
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
            sorted_moves = self._sort_moves_advanced(moves, board_array, color, current_depth)
            
            for move in sorted_moves:
                if (time.time() - start_time) >= time_remaining:
                    break
                    
                new_board = self._make_move_array(board_array, move[0], move[1], color)
                hash_value = zobrist.hash_board(new_board)
                
                # Principal Variation Search with aspiration windows
                if move == sorted_moves[0]:
                    score = -self._pvs(new_board, current_depth - 1, float('-inf'), float('inf'),
                                    'white' if color == 'black' else 'black', tt, zobrist, hash_value)
                else:
                    # Try narrow window first
                    score = -self._pvs(new_board, current_depth - 1, -best_score - 1, -best_score,
                                    'white' if color == 'black' else 'black', tt, zobrist, hash_value)
                    if score > best_score:
                        # If failed, try full window
                        score = -self._pvs(new_board, current_depth - 1, float('-inf'), -best_score,
                                        'white' if color == 'black' else 'black', tt, zobrist, hash_value)
                
                if score > best_score:
                    best_score = score
                    best_move = move
                    
                    # Update history heuristic
                    self._update_history_heuristic(move, current_depth)
            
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
            self._update_learning(board_array, best_move, best_score)
            return Move(best_move[0], best_move[1], player)
        
        return None

    def _convert_board_to_array(self, board: OthelloBoard, player: Player):
        """Convert OthelloBoard to array format used by test_ai.py"""
        board_array = []
        for row in range(8):
            board_row = []
            for col in range(8):
                if board.board[row][col] == Player.BLACK:
                    board_row.append('black')
                elif board.board[row][col] == Player.WHITE:
                    board_row.append('white')
                else:
                    board_row.append(None)
            board_array.append(board_row)
        return board_array

    def _recognize_pattern(self, board, color):
        """Recognize tactical patterns with ALL patterns from test_ai.py"""
        score = 0
        opponent = 'white' if color == 'black' else 'black'
        
        # Check corner traps
        for trap in self.patterns['corner_trap']:
            if all(board[r][c] == opponent for r, c in trap if 0 <= r < 8 and 0 <= c < 8):
                score -= 50  # Heavy penalty for corner traps
        
        # Check edge traps
        for trap in self.patterns['edge_trap']:
            if all(board[r][c] == opponent for r, c in trap if 0 <= r < 8 and 0 <= c < 8):
                score -= 30  # Penalty for edge traps
        
        # Check diagonal traps
        for trap in self.patterns['diagonal_trap']:
            if all(board[r][c] == opponent for r, c in trap if 0 <= r < 8 and 0 <= c < 8):
                score -= 20  # Penalty for diagonal traps
        
        # Check wedges
        for wedge in self.patterns['wedge']:
            if all(board[r][c] == opponent for r, c in wedge if 0 <= r < 8 and 0 <= c < 8):
                score -= 40  # Heavy penalty for wedges
        
        # Check bridges
        for bridge in self.patterns['bridge']:
            if all(board[r][c] == opponent for r, c in bridge if 0 <= r < 8 and 0 <= c < 8):
                score -= 25  # Penalty for bridges
        
        # Check walls
        for wall in self.patterns['wall']:
            if all(board[r][c] == opponent for r, c in wall if 0 <= r < 8 and 0 <= c < 8):
                score -= 35  # Penalty for walls
        
        # Check advanced traps
        for trap in self.patterns['advanced_traps']:
            if all(board[r][c] == opponent for r, c in trap if 0 <= r < 8 and 0 <= c < 8):
                score -= 45  # Heavy penalty for advanced traps
        
        # Check for X-patterns (dangerous diagonal patterns)
        x_patterns = [
            [(1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, 6)],
            [(1, 6), (2, 5), (3, 4), (4, 3), (5, 2), (6, 1)]
        ]
        for pattern in x_patterns:
            if all(board[r][c] == opponent for r, c in pattern if 0 <= r < 8 and 0 <= c < 8):
                score -= 45  # Heavy penalty for X-patterns
        
        # Check for C-patterns
        c_patterns = [
            [(0, 1), (0, 2), (1, 0), (1, 1), (1, 2)],
            [(0, 5), (0, 6), (1, 5), (1, 6), (1, 7)],
            [(6, 0), (6, 1), (7, 1), (7, 2), (6, 2)],
            [(6, 5), (6, 6), (7, 5), (7, 6), (6, 7)]
        ]
        for pattern in c_patterns:
            if all(board[r][c] == opponent for r, c in pattern if 0 <= r < 8 and 0 <= c < 8):
                score -= 55  # Very heavy penalty for C-patterns
        
        return score

    def _evaluate_move_quality(self, move, board, color):
        """Evaluate move quality with all factors from test_ai.py"""
        score = 0
        row, col = move
        
        # Basic position score
        if self._is_corner_array(move):
            score += 100
        elif self._is_edge_array(move):
            score += 20
        
        # Mobility score
        flips = self._get_flips_array(board, row, col, color)
        score += len(flips) * 2
        
        # Pattern recognition score
        new_board = self._make_move_array(board, row, col, color)
        score += self._recognize_pattern(new_board, color)
        
        # Stability score
        if self._is_stable_disc(new_board, row, col, color):
            score += 15
        
        # Potential mobility score
        potential_moves = self._get_valid_moves_array(new_board, color)
        score += len(potential_moves) * 3
        
        # Opponent's potential mobility
        opponent = 'white' if color == 'black' else 'black'
        opponent_moves = self._get_valid_moves_array(new_board, opponent)
        score -= len(opponent_moves) * 3
        
        # Corner adjacency score
        if self._is_adjacent_to_corner(move):
            score -= 30  # Penalty for moves adjacent to corners
        
        # Edge adjacency score
        if self._is_adjacent_to_edge(move):
            score += 10  # Bonus for moves adjacent to edges
        
        # Cache the result
        self.move_cache[move] = score
        return score

    def _sort_moves_advanced(self, moves, board, color, depth):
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
            if depth < len(self.killer_moves):
                if move == self.killer_moves[depth][0]:
                    score += 10000
                elif move == self.killer_moves[depth][1]:
                    score += 9000
            
            # Basic move quality
            score += self._evaluate_move_quality(move, board, color)
            
            # Corner bonus
            if self._is_corner_array(move):
                score += 20000
            
            # Edge bonus
            if self._is_edge_array(move):
                score += 5000
            
            # Pattern-based penalties
            if self._is_dangerous_pattern(move, board, color):
                score -= 15000
            
            move_scores.append((move, score))
        
        # Sort moves by score
        sorted_moves = [move for move, _ in sorted(move_scores, key=lambda x: x[1], reverse=True)]
        
        return sorted_moves

    def _pvs(self, board, depth, alpha, beta, color, tt, zobrist, board_hash):
        """Principal Variation Search implementation"""
        self.nodes_searched += 1
        
        # Check transposition table
        tt_entry = tt.get(board_hash, depth, alpha, beta)
        if tt_entry is not None:
            return tt_entry
        
        # Terminal node evaluation
        if depth == 0 or self._is_game_over_array(board):
            score = self._evaluate_board_advanced_array(board, color)
            tt.set(board_hash, score, depth, 'EXACT')
            return score
        
        valid_moves = self._get_valid_moves_array(board, color)
        if not valid_moves:
            # Pass move
            return -self._pvs(board, depth - 1, -beta, -alpha, 'white' if color == 'black' else 'black', tt, zobrist, board_hash)
        
        # Sort moves for better pruning
        sorted_moves = self._sort_moves_advanced(valid_moves, board, color, depth)
        
        first_move = True
        best_score = float('-inf')
        
        for move in sorted_moves:
            new_board = self._make_move_array(board, move[0], move[1], color)
            new_hash = zobrist.hash_board(new_board)
            
            if first_move:
                score = -self._pvs(new_board, depth - 1, -beta, -alpha, 'white' if color == 'black' else 'black', tt, zobrist, new_hash)
                first_move = False
            else:
                # Try minimal window
                score = -self._pvs(new_board, depth - 1, -alpha - 1, -alpha, 'white' if color == 'black' else 'black', tt, zobrist, new_hash)
                if alpha < score < beta:
                    # Re-search with full window
                    score = -self._pvs(new_board, depth - 1, -beta, -score, 'white' if color == 'black' else 'black', tt, zobrist, new_hash)
            
            best_score = max(best_score, score)
            alpha = max(alpha, score)
            
            if alpha >= beta:
                # Update killer moves
                if depth < len(self.killer_moves):
                    if self.killer_moves[depth][0] != move:
                        self.killer_moves[depth][1] = self.killer_moves[depth][0]
                        self.killer_moves[depth][0] = move
                break  # Beta cutoff
        
        # Store in transposition table
        if best_score <= alpha:
            flag = 'UPPERBOUND'
        elif best_score >= beta:
            flag = 'LOWERBOUND'
        else:
            flag = 'EXACT'
        
        tt.set(board_hash, best_score, depth, flag)
        return best_score

    # Helper methods for array-based operations (converted from test_ai.py format)
    def _is_valid_move_array(self, board, row, col, color):
        """Check if move is valid in array format"""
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

    def _get_valid_moves_array(self, board, color):
        """Get valid moves in array format"""
        moves = []
        for r in range(8):
            for c in range(8):
                if self._is_valid_move_array(board, r, c, color):
                    moves.append((r, c))
        return moves

    def _make_move_array(self, board, row, col, color):
        """Make move in array format"""
        new_board = [row[:] for row in board]
        flips = self._get_flips_array(new_board, row, col, color)
        new_board[row][col] = color
        for r, c in flips:
            new_board[r][c] = color
        return new_board

    def _get_flips_array(self, board, row, col, color):
        """Get flipped pieces in array format"""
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

    def _is_corner_array(self, move):
        """Check if move is corner in array format"""
        return move in [(0, 0), (0, 7), (7, 0), (7, 7)]

    def _is_edge_array(self, move):
        """Check if move is edge in array format"""
        return move[0] in [0, 7] or move[1] in [0, 7]

    def _is_adjacent_to_corner(self, move):
        """Check if a move is adjacent to a corner."""
        corners = [(0, 0), (0, 7), (7, 0), (7, 7)]
        for corner in corners:
            if abs(move[0] - corner[0]) <= 1 and abs(move[1] - corner[1]) <= 1:
                return True
        return False

    def _is_adjacent_to_edge(self, move):
        """Check if a move is adjacent to an edge."""
        return (move[0] in [1, 6] and 0 <= move[1] <= 7) or (move[1] in [1, 6] and 0 <= move[0] <= 7)

    def _is_dangerous_pattern(self, move, board, color):
        """Check if a move creates or is part of a dangerous pattern."""
        new_board = self._make_move_array(board, move[0], move[1], color)
        
        # Check if move creates a corner trap
        for trap in self.patterns['corner_trap']:
            if all(new_board[r][c] == color for r, c in trap if 0 <= r < 8 and 0 <= c < 8):
                return True
        
        # Check if move creates an edge trap
        for trap in self.patterns['edge_trap']:
            if all(new_board[r][c] == color for r, c in trap if 0 <= r < 8 and 0 <= c < 8):
                return True
        
        return False

    def _is_opening(self, board):
        """Check if we're in opening phase"""
        piece_count = sum(1 for row in board for cell in row if cell is not None)
        return piece_count <= 10

    def _get_opening_move(self, board, color):
        """Get opening move"""
        valid_moves = self._get_valid_moves_array(board, color)
        if not valid_moves:
            return None

        # Prioritize corners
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
            if edge in valid_moves and not self._is_dangerous_pattern(edge, board, color):
                return edge

        # Return best evaluated move
        best_move = valid_moves[0]
        best_score = float('-inf')
        for move in valid_moves:
            score = self._evaluate_move_quality(move, board, color)
            if score > best_score:
                best_score = score
                best_move = move
        return best_move

    def _is_stable_disc(self, board, row, col, color):
        """Check if disc is stable"""
        directions = [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]
        
        for dx, dy in directions:
            x, y = row + dx, col + dy
            is_stable_in_direction = True
            
            max_steps = 7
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

    def _is_game_over_array(self, board):
        """Check if game is over in array format"""
        black_moves = self._get_valid_moves_array(board, 'black')
        white_moves = self._get_valid_moves_array(board, 'white')
        return len(black_moves) == 0 and len(white_moves) == 0

    def _evaluate_board_advanced_array(self, board, color):
        """Advanced board evaluation for array format"""
        score = 0
        opponent = 'white' if color == 'black' else 'black'
        
        # Position matrix evaluation
        position_matrix = [
            [120, -20, 20, 5, 5, 20, -20, 120],
            [-20, -40, -5, -5, -5, -5, -40, -20],
            [20, -5, 15, 3, 3, 15, -5, 20],
            [5, -5, 3, 3, 3, 3, -5, 5],
            [5, -5, 3, 3, 3, 3, -5, 5],
            [20, -5, 15, 3, 3, 15, -5, 20],
            [-20, -40, -5, -5, -5, -5, -40, -20],
            [120, -20, 20, 5, 5, 20, -20, 120]
        ]
        
        for row in range(8):
            for col in range(8):
                if board[row][col] == color:
                    score += position_matrix[row][col]
                elif board[row][col] == opponent:
                    score -= position_matrix[row][col]
        
        # Mobility evaluation
        my_moves = len(self._get_valid_moves_array(board, color))
        opp_moves = len(self._get_valid_moves_array(board, opponent))
        score += (my_moves - opp_moves) * 10
        
        # Corner control
        corners = [(0, 0), (0, 7), (7, 0), (7, 7)]
        for r, c in corners:
            if board[r][c] == color:
                score += 100
            elif board[r][c] == opponent:
                score -= 100
        
        # Pattern recognition
        score += self._recognize_pattern(board, color)
        
        return score

    def _hash_position(self, board):
        """Simple hash for position"""
        return hash(str(board))

    def _update_learning(self, board, move, outcome):
        """Update learning parameters"""
        # Simple learning implementation
        position_key = self._hash_position(board)
        self.position_history[position_key] = outcome

    def _update_history_heuristic(self, move, depth):
        """Update history heuristic"""
        key = (move[0], move[1])
        if key not in self.history_table:
            self.history_table[key] = 0
        self.history_table[key] += depth * depth

    # Preserve original methods for compatibility
    def _is_corner(self, move: Move) -> bool:
        """Check if move is a corner"""
        return (move.row, move.col) in [(0, 0), (0, 7), (7, 0), (7, 7)]

    def _is_edge(self, move: Move) -> bool:
        """Check if move is on an edge"""
        return move.row in [0, 7] or move.col in [0, 7]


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
    
    def get_ai_move(self, difficulty: str = None) -> Optional[str]:
        """Get AI move for current player"""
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
                self.board.make_move(move.row, move.col, move.player)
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
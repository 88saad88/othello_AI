from .othello_engine import Player, Move
from . import othello_ai

class HardAIWrapper:
    """Python wrapper for the C implementation of HardAI"""
    
    def __init__(self):
        self.difficulty = "hard"
    
    def get_move(self, board, player):
        """Get the best move using the C implementation"""
        # Convert board to format expected by C code
        board_array = []
        for row in range(8):
            board_row = []
            for col in range(8):
                if board.board[row][col] == Player.BLACK:
                    board_row.append('B')
                elif board.board[row][col] == Player.WHITE:
                    board_row.append('W')
                else:
                    board_row.append(None)
            board_array.append(board_row)
        
        # Convert player to numeric format (1 for black, 2 for white)
        player_num = 1 if player == Player.BLACK else 2
        
        # Calculate empty squares for depth determination
        empty_count = sum(1 for row in board.board for cell in row if cell is None)
        
        # Use maximal depth based on empty squares
        # For endgame (≤10 empty squares), use empty_count + 2
        # For midgame (11-20 empty squares), use empty_count
        # For opening (>20 empty squares), use 15
        if empty_count <= 10:
            max_depth = empty_count + 2  # Exhaustive search in endgame
        elif empty_count <= 20:
            max_depth = empty_count  # Full depth in midgame
        else:
            max_depth = 15  # Fixed depth in opening
        
        row, col = othello_ai.get_best_move(board_array, player_num, max_depth)
        
        if row == -1 or col == -1:  # No valid moves
            return None
            
        return Move(row, col, player) 
from .othello_engine import Player, Move
from . import othello_ai
import traceback
import sys

class HardAIWrapper:
    """Python wrapper for the C implementation of HardAI"""
    
    def __init__(self):
        self.difficulty = "hard"
        self.last_error = None
    
    def get_move(self, board, player):
        """Get the best move using the C implementation"""
        try:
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
            
            # Adjust depth based on game phase and available memory
            if empty_count <= 8:
                max_depth = min(empty_count + 4, 12)  # Endgame
            elif empty_count <= 12:
                max_depth = min(empty_count + 2, 14)  # Late midgame
            elif empty_count <= 20:
                max_depth = min(16, empty_count + 4)  # Midgame
            elif empty_count <= 35:
                max_depth = 10  # Early midgame
            else:
                max_depth = 6   # Opening (very shallow)
            
            # Safety limit to prevent excessive memory usage
            max_depth = min(max_depth, 12)
            
            print(f"🧠 IA C Hard: Profondeur {max_depth} pour {empty_count} cases vides")
            
            # Get move from C implementation with error handling
            try:
                int ret = pthread_mutex_lock(&globals.mutex);
                printf("[DEBUG] pthread_mutex_lock: %d\n", ret);
                row, col = othello_ai.get_best_move(board_array, player_num, max_depth)
            except Exception as e:
                print(f"⚠️ Error in C AI: {str(e)}")
                print(traceback.format_exc())
                self.last_error = str(e)
                return None
            
            if row == -1 or col == -1:  # No valid moves
                return None
                
            return Move(row, col, player)
            
        except Exception as e:
            print(f"⚠️ Error in AI wrapper: {str(e)}")
            print(traceback.format_exc())
            self.last_error = str(e)
            return None 
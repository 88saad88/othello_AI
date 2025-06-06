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
            
            # 🚀 PROFONDEUR HAUTE PERFORMANCE - MAX 26, MIN 18 🚀
            if empty_count <= 4:
                max_depth = 26                        # 🚀 Endgame ultra profond
            elif empty_count <= 8:
                max_depth = 24                        # 🚀 Late game très profond
            elif empty_count <= 12:
                max_depth = 22                        # 🚀 Midgame profond
            elif empty_count <= 20:
                max_depth = 21                        # 🚀 Early midgame profond
            elif empty_count <= 30:
                max_depth = 20                        # 🚀 Opening profond
            elif empty_count <= 40:
                max_depth = 19                        # 🚀 Early opening profond
            elif empty_count <= 50:
                max_depth = 18                        # 🚀 Very early profond
            else:
                max_depth = 18                        # 🚀 First moves minimum
            
            print(f"🔥 IA C Hard AGRESSIVE: Profondeur {max_depth} pour {empty_count} cases vides")
            
            # 🔥 RASPBERRY PI - ZERO THREADING, ZERO SIGNAL 🔥
            import time
            
            try:
                start_time = time.time()
                print(f"🔥 IA C Raspberry Pi - Profondeur {max_depth}")
                
                # Direct call - no timeout, no threading, no signal
                row, col = othello_ai.get_best_move(board_array, player_num, max_depth)
                elapsed = time.time() - start_time
                
                print(f"⚡ IA C terminée en {elapsed:.2f}s")
                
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
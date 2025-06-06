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
            
            # 🔥 VERSION AGRESSIVE - PROFONDEUR MAXIMALE 🔥
            if empty_count <= 4:
                max_depth = 25                        # 🔥 Endgame brutal - résolution complète
            elif empty_count <= 8:
                max_depth = 20                        # 🔥 Late game intense
            elif empty_count <= 12:
                max_depth = 18                        # 🔥 Midgame fort
            elif empty_count <= 20:
                max_depth = 16                        # 🔥 Early midgame solide
            elif empty_count <= 30:
                max_depth = 14                        # 🔥 Opening intelligent
            else:
                max_depth = 12                        # 🔥 Très early raisonnable
            
            print(f"🔥 IA C Hard AGRESSIVE: Profondeur {max_depth} pour {empty_count} cases vides")
            
            # Get move from C implementation with timeout protection
            import signal
            import time
            
            def timeout_handler(signum, frame):
                raise TimeoutError(f"IA timeout après {timeout_seconds}s")
            
            # Timeout dynamique basé sur la profondeur
            timeout_seconds = max(8, max_depth * 0.8)  # 0.8s par niveau + minimum 8s
            
            try:
                signal.signal(signal.SIGALRM, timeout_handler)
                signal.alarm(int(timeout_seconds))
                
                start_time = time.time()
                row, col = othello_ai.get_best_move(board_array, player_num, max_depth)
                elapsed = time.time() - start_time
                
                print(f"⚡ Calcul terminé en {elapsed:.2f}s (timeout: {timeout_seconds}s)")
                
            except TimeoutError as e:
                print(f"⏰ Timeout IA C: {str(e)} - Utilisation profondeur réduite")
                # Fallback avec profondeur réduite
                reduced_depth = max(6, max_depth // 2)
                print(f"🔄 Retry avec profondeur {reduced_depth}")
                row, col = othello_ai.get_best_move(board_array, player_num, reduced_depth)
            except Exception as e:
                print(f"⚠️ Error in C AI: {str(e)}")
                print(traceback.format_exc())
                self.last_error = str(e)
                return None
            finally:
                signal.alarm(0)  # Cancel timeout
            
            if row == -1 or col == -1:  # No valid moves
                return None
                
            return Move(row, col, player)
            
        except Exception as e:
            print(f"⚠️ Error in AI wrapper: {str(e)}")
            print(traceback.format_exc())
            self.last_error = str(e)
            return None 
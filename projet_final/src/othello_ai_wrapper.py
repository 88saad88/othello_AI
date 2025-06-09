from .othello_engine import Player, Move
from . import othello_ai
import traceback
import sys
import subprocess
import os
import time

class CServerManager:
    def __init__(self):
        self.process = None
        self.server_path = os.path.join(os.path.dirname(__file__), "othello_server")  # Adjust if needed

    def start(self):
        if self.process is None or self.process.poll() is not None:
            self.process = subprocess.Popen([self.server_path], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            print("Started C Othello server.")
            time.sleep(1)  # Give the server a moment to start

    def stop(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.process.kill()
            print("Stopped C Othello server.")

# Singleton instance for the server manager
c_server = CServerManager()
c_server.start()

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
            
            # 🔥 RASPBERRY PI STABLE - PAS DE CRASH 🔥
            if empty_count <= 4:
                max_depth = 16                        # 🔥 Endgame stable RPi
            elif empty_count <= 8:
                max_depth = 14                        # 🔥 Late game stable RPi
            elif empty_count <= 12:
                max_depth = 12                        # 🔥 Midgame stable RPi
            elif empty_count <= 20:
                max_depth = 10                        # 🔥 Early midgame stable RPi
            elif empty_count <= 30:
                max_depth = 8                         # 🔥 Opening stable RPi
            else:
                max_depth = 6                         # 🔥 Très early stable RPi
            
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

# Optionally, add a cleanup hook if you want to stop the server on exit:
# import atexit
# atexit.register(c_server.stop) 
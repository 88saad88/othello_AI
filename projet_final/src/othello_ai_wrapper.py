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
        
        # 🚀 PROFONDEUR AUGMENTÉE pour l'IA C optimisée
        # Endgame: recherche exhaustive complète
        # Midgame: profondeur très élevée  
        # Opening: profondeur élevée pour analyse stratégique
        if empty_count <= 8:
            max_depth = empty_count + 4  # Recherche exhaustive complete
        elif empty_count <= 12:
            max_depth = empty_count + 2  # Très profond en fin de partie
        elif empty_count <= 20:
            max_depth = min(18, empty_count + 6)  # Profondeur élevée en milieu
        elif empty_count <= 35:
            max_depth = 20  # Profondeur élevée en ouverture
        else:
            max_depth = 18  # Profondeur modérée très tôt
        
        # Limiter pour éviter les timeouts excessifs
        max_depth = min(max_depth, 22)
        
        print(f"🧠 IA C Hard: Profondeur {max_depth} pour {empty_count} cases vides")
        
        row, col = othello_ai.get_best_move(board_array, player_num, max_depth)
        
        if row == -1 or col == -1:  # No valid moves
            return None
            
        return Move(row, col, player) 
import numpy as np
import time
from othello_tflite import OthelloTFLiteAI
import matplotlib.pyplot as plt
import seaborn as sns

class OthelloBenchmark:
    def __init__(self):
        self.board = np.zeros((8, 8))
        self.initialize_board()
        self.tflite_ai = OthelloTFLiteAI("othello_model.tflite")
        
    def initialize_board(self):
        self.board = np.zeros((8, 8))
        self.board[3][3] = 1  # white
        self.board[3][4] = -1  # black
        self.board[4][3] = -1  # black
        self.board[4][4] = 1  # white

    def get_valid_moves(self, player):
        valid_moves = []
        for i in range(8):
            for j in range(8):
                if self.is_valid_move(i, j, player):
                    valid_moves.append((i, j))
        return valid_moves

    def is_valid_move(self, row, col, player):
        if self.board[row][col] != 0:
            return False

        directions = [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]
        for dx, dy in directions:
            if self.would_flip(row, col, dx, dy, player):
                return True
        return False

    def would_flip(self, row, col, dx, dy, player):
        x, y = row + dx, col + dy
        if not (0 <= x < 8 and 0 <= y < 8):
            return False
        if self.board[x][y] != -player:
            return False
        
        while 0 <= x < 8 and 0 <= y < 8:
            if self.board[x][y] == 0:
                return False
            if self.board[x][y] == player:
                return True
            x += dx
            y += dy
        return False

    def make_move(self, row, col, player):
        if not self.is_valid_move(row, col, player):
            return False

        self.board[row][col] = player
        directions = [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]
        for dx, dy in directions:
            if self.would_flip(row, col, dx, dy, player):
                x, y = row + dx, col + dy
                while self.board[x][y] != player:
                    self.board[x][y] = player
                    x += dx
                    y += dy
        return True

    def get_random_move(self, player):
        valid_moves = self.get_valid_moves(player)
        if not valid_moves:
            return None
        return valid_moves[np.random.randint(len(valid_moves))]

    def get_medium_move(self, player):
        valid_moves = self.get_valid_moves(player)
        if not valid_moves:
            return None

        weights = [
            [100, -20, 10, 5, 5, 10, -20, 100],
            [-20, -50, -2, -2, -2, -2, -50, -20],
            [10, -2, -1, -1, -1, -1, -2, 10],
            [5, -2, -1, -1, -1, -1, -2, 5],
            [5, -2, -1, -1, -1, -1, -2, 5],
            [10, -2, -1, -1, -1, -1, -2, 10],
            [-20, -50, -2, -2, -2, -2, -50, -20],
            [100, -20, 10, 5, 5, 10, -20, 100]
        ]

        best_score = float('-inf')
        best_move = None
        for move in valid_moves:
            score = weights[move[0]][move[1]]
            if score > best_score:
                best_score = score
                best_move = move
        return best_move

    def get_hard_move(self, player):
        valid_moves = self.get_valid_moves(player)
        if not valid_moves:
            return None

        weights = [
            [120, -20,  20,   5,   5,  20, -20, 120],
            [-20, -40,  -5,  -5,  -5,  -5, -40, -20],
            [ 20,  -5,  15,   3,   3,  15,  -5,  20],
            [  5,  -5,   3,   3,   3,   3,  -5,   5],
            [  5,  -5,   3,   3,   3,   3,  -5,   5],
            [ 20,  -5,  15,   3,   3,  15,  -5,  20],
            [-20, -40,  -5,  -5,  -5,  -5, -40, -20],
            [120, -20,  20,   5,   5,  20, -20, 120]
        ]

        best_score = float('-inf')
        best_move = None
        for move in valid_moves:
            score = weights[move[0]][move[1]]
            
            # Bonus pour les coins
            if (move[0] == 0 or move[0] == 7) and (move[1] == 0 or move[1] == 7):
                score += 100
            
            # Malus pour les cases adjacentes aux coins
            if ((move[0] == 0 or move[0] == 1 or move[0] == 6 or move[0] == 7) and 
                (move[1] == 0 or move[1] == 1 or move[1] == 6 or move[1] == 7)):
                if not ((move[0] == 0 or move[0] == 7) and (move[1] == 0 or move[1] == 7)):
                    score -= 50

            if score > best_score:
                best_score = score
                best_move = move
        return best_move

    def get_tflite_move(self, player):
        valid_moves = self.get_valid_moves(player)
        if not valid_moves:
            return None

        board_for_ai = self.board.copy()
        if player == -1:
            board_for_ai = -board_for_ai

        # Obtenir les probabilités du modèle
        probabilities = self.tflite_ai.predict_next_move_probabilities(board_for_ai)
        
        # Convertir en tableau numpy si nécessaire
        if not isinstance(probabilities, np.ndarray):
            probabilities = np.array(probabilities)
            
        # Reshape en 8x8 et normaliser
        if probabilities.ndim == 1:
            probabilities = probabilities.reshape(8, 8)
            
        # Normaliser les probabilités pour les coups valides uniquement
        valid_probs = np.zeros_like(probabilities)
        for move in valid_moves:
            valid_probs[move[0], move[1]] = probabilities[move[0], move[1]]
            
        # Si toutes les probabilités sont 0, utiliser une stratégie de secours
        if np.sum(valid_probs) == 0:
            # Utiliser une stratégie basée sur la position
            weights = [
                [120, -20,  20,   5,   5,  20, -20, 120],
                [-20, -40,  -5,  -5,  -5,  -5, -40, -20],
                [ 20,  -5,  15,   3,   3,  15,  -5,  20],
                [  5,  -5,   3,   3,   3,   3,  -5,   5],
                [  5,  -5,   3,   3,   3,   3,  -5,   5],
                [ 20,  -5,  15,   3,   3,  15,  -5,  20],
                [-20, -40,  -5,  -5,  -5,  -5, -40, -20],
                [120, -20,  20,   5,   5,  20, -20, 120]
            ]
            best_score = float('-inf')
            best_move = None
            for move in valid_moves:
                score = weights[move[0]][move[1]]
                if score > best_score:
                    best_score = score
                    best_move = move
            return best_move
            
        # Sinon, utiliser les probabilités du modèle
        best_prob = float('-inf')
        best_move = None
        for move in valid_moves:
            prob = valid_probs[move[0], move[1]]
            if prob > best_prob:
                best_prob = prob
                best_move = move
                
        return best_move

    def get_ntest_move(self, player):
        valid_moves = self.get_valid_moves(player)
        if not valid_moves:
            return None

        weights = [
            [120, -20,  20,   5,   5,  20, -20, 120],
            [-20, -40,  -5,  -5,  -5,  -5, -40, -20],
            [ 20,  -5,  15,   3,   3,  15,  -5,  20],
            [  5,  -5,   3,   3,   3,   3,  -5,   5],
            [  5,  -5,   3,   3,   3,   3,  -5,   5],
            [ 20,  -5,  15,   3,   3,  15,  -5,  20],
            [-20, -40,  -5,  -5,  -5,  -5, -40, -20],
            [120, -20,  20,   5,   5,  20, -20, 120]
        ]

        best_score = float('-inf')
        best_move = None
        for move in valid_moves:
            score = weights[move[0]][move[1]]
            
            # Bonus pour les coins
            if (move[0] == 0 or move[0] == 7) and (move[1] == 0 or move[1] == 7):
                score += 100
            
            # Bonus pour les bords
            elif move[0] == 0 or move[0] == 7 or move[1] == 0 or move[1] == 7:
                score += 20
            
            # Malus pour les cases adjacentes aux coins
            if ((move[0] == 0 or move[0] == 1 or move[0] == 6 or move[0] == 7) and 
                (move[1] == 0 or move[1] == 1 or move[1] == 6 or move[1] == 7)):
                if not ((move[0] == 0 or move[0] == 7) and (move[1] == 0 or move[1] == 7)):
                    score -= 50

            # Évaluer la mobilité future
            temp_board = self.board.copy()
            temp_board[move[0]][move[1]] = player
            for dx, dy in [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]:
                x, y = move[0] + dx, move[1] + dy
                while 0 <= x < 8 and 0 <= y < 8 and temp_board[x][y] == -player:
                    temp_board[x][y] = player
                    x += dx
                    y += dy

            # Compter les coups valides après ce coup
            next_player = -player
            mobility = 0
            for i in range(8):
                for j in range(8):
                    if self.is_valid_move_for_board(temp_board, i, j, next_player):
                        mobility += 1

            # Pénaliser les coups qui donnent beaucoup d'options à l'adversaire
            score -= mobility * 5

            if score > best_score:
                best_score = score
                best_move = move
        return best_move

    def is_valid_move_for_board(self, board, row, col, player):
        if board[row][col] != 0:
            return False

        directions = [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)]
        for dx, dy in directions:
            x, y = row + dx, col + dy
            if not (0 <= x < 8 and 0 <= y < 8):
                continue
            if board[x][y] != -player:
                continue
            
            while 0 <= x < 8 and 0 <= y < 8:
                if board[x][y] == 0:
                    break
                if board[x][y] == player:
                    return True
                x += dx
                y += dy
        return False

    def play_game(self, ai1_type, ai2_type):
        self.initialize_board()
        current_player = -1  # black starts
        moves_count = 0
        max_moves = 60
        consecutive_passes = 0
        
        game_stats = {
            ai1_type: {"time": [], "pieces": [], "corners": [], "mobility": []},
            ai2_type: {"time": [], "pieces": [], "corners": [], "mobility": []}
        }
        
        while moves_count < max_moves:
            ai_type = ai1_type if current_player == -1 else ai2_type
            
            # Vérifier les coups valides
            valid_moves = self.get_valid_moves(current_player)
            if not valid_moves:
                consecutive_passes += 1
                if consecutive_passes >= 2:
                    break
                current_player *= -1
                continue
            
            consecutive_passes = 0
            
            # Obtenir le coup de l'IA
            start_time = time.time()
            if ai_type == "random":
                move = self.get_random_move(current_player)
            elif ai_type == "medium":
                move = self.get_medium_move(current_player)
            elif ai_type == "hard":
                move = self.get_hard_move(current_player)
            elif ai_type == "tflite":
                move = self.get_tflite_move(current_player)
            elif ai_type == "ntest":
                move = self.get_ntest_move(current_player)
            end_time = time.time()
            
            if move is None:
                current_player *= -1
                continue
            
            # Jouer le coup
            self.make_move(move[0], move[1], current_player)
            moves_count += 1
            
            # Enregistrer les statistiques
            game_stats[ai_type]["time"].append(end_time - start_time)
            game_stats[ai_type]["pieces"].append(np.sum(self.board == current_player))
            game_stats[ai_type]["corners"].append(sum(1 for i, j in [(0,0), (0,7), (7,0), (7,7)] 
                                                    if self.board[i][j] == current_player))
            game_stats[ai_type]["mobility"].append(len(self.get_valid_moves(current_player)))
            
            current_player *= -1
        
        # Déterminer le gagnant
        black_pieces = np.sum(self.board == -1)
        white_pieces = np.sum(self.board == 1)
        
        if black_pieces > white_pieces:
            winner = ai1_type
        elif white_pieces > black_pieces:
            winner = ai2_type
        else:
            winner = "draw"
            
        return winner, game_stats

    def run_benchmark(self, num_games=100):
        results = {
            "random": {"wins": 0, "time": [], "pieces": [], "corners": [], "mobility": []},
            "medium": {"wins": 0, "time": [], "pieces": [], "corners": [], "mobility": []},
            "hard": {"wins": 0, "time": [], "pieces": [], "corners": [], "mobility": []},
            "tflite": {"wins": 0, "time": [], "pieces": [], "corners": [], "mobility": []},
            "ntest": {"wins": 0, "time": [], "pieces": [], "corners": [], "mobility": []}
        }

        ai_types = ["random", "medium", "hard", "tflite", "ntest"]
        total_games = 0
        
        print("Démarrage du benchmark...")
        for ai1 in ai_types:
            for ai2 in ai_types:
                if ai1 != ai2:
                    games_per_pair = num_games // 10
                    print(f"\n{ai1} vs {ai2}: {games_per_pair} parties")
                    for game in range(games_per_pair):
                        winner, game_stats = self.play_game(ai1, ai2)
                        
                        if winner != "draw":
                            results[winner]["wins"] += 1
                            print(f"Partie {game+1}: {winner} gagne")
                        else:
                            print(f"Partie {game+1}: Égalité")
                        
                        # Accumuler les statistiques
                        for ai in [ai1, ai2]:
                            for stat in ["time", "pieces", "corners", "mobility"]:
                                results[ai][stat].extend(game_stats[ai][stat])
                        
                        total_games += 1

        print(f"\nBenchmark terminé : {total_games} parties jouées")
        return results

    def plot_results(self, results):
        # Create a figure with 5 subplots in a row and extra space at bottom for legend
        fig = plt.figure(figsize=(35, 12))
        gs = fig.add_gridspec(2, 5, height_ratios=[4, 1], hspace=0.5, wspace=0.4)
        
        # Create subplots
        ax1 = fig.add_subplot(gs[0, 0])
        ax2 = fig.add_subplot(gs[0, 1])
        ax3 = fig.add_subplot(gs[0, 2])
        ax4 = fig.add_subplot(gs[0, 3])
        ax5 = fig.add_subplot(gs[0, 4])
        
        # General style
        plt.style.use('default')
        
        # 1. Win rate
        wins = [results[ai]["wins"] for ai in ["random", "medium", "hard", "tflite", "ntest"]]
        bars1 = ax1.bar(["Random", "Medium", "Hard", "TFLite", "NTest"], wins, color='#1f77b4', width=0.8)
        ax1.set_title("Total Wins", pad=40, fontsize=24, fontweight='bold')
        ax1.set_ylabel("Number of Wins", fontsize=20)
        ax1.tick_params(axis='x', rotation=45, labelsize=16)
        ax1.tick_params(axis='y', labelsize=16)
        ax1.set_ylim(0, max(wins) * 1.15)  # Add 15% space for labels
        for bar in bars1:
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2., height,
                    f'{int(height)}',
                    ha='center', va='bottom', fontsize=18)
        
        # 2. Average thinking time
        times = [np.mean(results[ai]["time"]) for ai in ["random", "medium", "hard", "tflite", "ntest"]]
        bars2 = ax2.bar(["Random", "Medium", "Hard", "TFLite", "NTest"], times, color='#2ca02c', width=0.8)
        ax2.set_title("Average Thinking Time", pad=40, fontsize=24, fontweight='bold')
        ax2.set_ylabel("Seconds", fontsize=20)
        ax2.tick_params(axis='x', rotation=45, labelsize=16)
        ax2.tick_params(axis='y', labelsize=16)
        ax2.set_ylim(0, max(times) * 1.15)
        for bar in bars2:
            height = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.3f}s',
                    ha='center', va='bottom', fontsize=18)
        
        # 3. Average pieces captured
        pieces = [np.mean(results[ai]["pieces"]) for ai in ["random", "medium", "hard", "tflite", "ntest"]]
        bars3 = ax3.bar(["Random", "Medium", "Hard", "TFLite", "NTest"], pieces, color='#ff7f0e', width=0.8)
        ax3.set_title("Average Pieces Captured", pad=40, fontsize=24, fontweight='bold')
        ax3.set_ylabel("Pieces", fontsize=20)
        ax3.tick_params(axis='x', rotation=45, labelsize=16)
        ax3.tick_params(axis='y', labelsize=16)
        ax3.set_ylim(0, max(pieces) * 1.15)
        for bar in bars3:
            height = bar.get_height()
            ax3.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.1f}',
                    ha='center', va='bottom', fontsize=18)
        
        # 4. Corner capture rate
        corners = [np.mean(results[ai]["corners"]) for ai in ["random", "medium", "hard", "tflite", "ntest"]]
        bars4 = ax4.bar(["Random", "Medium", "Hard", "TFLite", "NTest"], corners, color='#d62728', width=0.8)
        ax4.set_title("Average Corners Captured", pad=40, fontsize=24, fontweight='bold')
        ax4.set_ylabel("Corners", fontsize=20)
        ax4.tick_params(axis='x', rotation=45, labelsize=16)
        ax4.tick_params(axis='y', labelsize=16)
        ax4.set_ylim(0, max(corners) * 1.15)
        for bar in bars4:
            height = bar.get_height()
            ax4.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.1f}',
                    ha='center', va='bottom', fontsize=18)
        
        # 5. Average mobility
        mobility = [np.mean(results[ai]["mobility"]) for ai in ["random", "medium", "hard", "tflite", "ntest"]]
        bars5 = ax5.bar(["Random", "Medium", "Hard", "TFLite", "NTest"], mobility, color='#9467bd', width=0.8)
        ax5.set_title("Average Mobility", pad=40, fontsize=24, fontweight='bold')
        ax5.set_ylabel("Valid Moves", fontsize=20)
        ax5.tick_params(axis='x', rotation=45, labelsize=16)
        ax5.tick_params(axis='y', labelsize=16)
        ax5.set_ylim(0, max(mobility) * 1.15)
        for bar in bars5:
            height = bar.get_height()
            ax5.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.1f}',
                    ha='center', va='bottom', fontsize=18)
        
        # Add general title at the top
        fig.suptitle("AI Performance Comparison", fontsize=28, fontweight='bold', y=0.98)
        
        # Add explanatory legend at the bottom spanning all columns
        legend_ax = fig.add_subplot(gs[1, :])
        legend_ax.axis('off')
        legend_text = (
            "AI Descriptions:  • Random: AI that plays randomly  • Medium: AI with basic strategy  • Hard: AI with advanced strategy  • TFLite: AI based on TensorFlow Lite  • NTest: AI with mobility strategy  |  "
            "Mobility represents the number of valid moves available at each turn. Higher mobility means more strategic options."
        )
        legend_ax.text(0.5, 0.5, legend_text, ha='center', va='center', fontsize=18, 
                      bbox=dict(facecolor='white', alpha=0.8, edgecolor='gray', boxstyle='round,pad=1'))
        
        # Adjust spacing
        plt.tight_layout()
        
        # Save with better resolution
        plt.savefig('ai_comparison.png', dpi=300, bbox_inches='tight', facecolor='white')
        plt.close()

if __name__ == "__main__":
    benchmark = OthelloBenchmark()
    results = benchmark.run_benchmark(num_games=100)
    benchmark.plot_results(results) 
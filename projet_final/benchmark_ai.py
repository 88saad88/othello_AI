import numpy as np
import time
from AI import OthelloAI
import matplotlib.pyplot as plt
import seaborn as sns

class OthelloBenchmark:
    def __init__(self):
        self.board = np.zeros((8, 8))
        self.initialize_board()
        # Removed: self.tflite_ai = OthelloTFLiteAI("othello_model.tflite")
        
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

    def get_new_tflite_move(self, player):
        board = []
        for i in range(8):
            row = []
            for j in range(8):
                if self.board[i][j] == -1:
                    row.append('black')
                elif self.board[i][j] == 1:
                    row.append('white')
                else:
                    row.append(None)
            board.append(row)
        player_str = 'black' if player == -1 else 'white'
        ai = OthelloAI(board, player_str)
        move = ai.get_hard_ai_move()
        print(f"[DEBUG] tflite AI ({player_str}) move: {move}")
        return move  # Will be None if no moves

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
                move = self.get_new_tflite_move(current_player)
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
                    games_per_pair = num_games // 2
                    print(f"\n{ai1} vs {ai2}: {games_per_pair} parties")
                    for game in range(games_per_pair):
                        winner, game_stats = self.play_game(ai1, ai2)
                        if winner != "draw":
                            results[winner]["wins"] += 1
                            print(f"Partie {game+1}: {winner} gagne")
                        else:
                            print(f"Partie {game+1}: Égalité")
                        for ai in [ai1, ai2]:
                            for stat in ["time", "pieces", "corners", "mobility"]:
                                results[ai][stat].extend(game_stats[ai][stat])
                        total_games += 1

        print(f"\nBenchmark terminé : {total_games} parties jouées")
        return results

    def plot_results(self, results):
        import matplotlib.pyplot as plt
        import numpy as np

        ai_labels = ["Random", "Medium", "Hard", "Othelai", "NTest"]
        ai_keys = ["random", "medium", "hard", "tflite", "ntest"]

        # Define a solid color for each subplot
        subplot_colors = ["#1f77b4", "#2ca02c", "#ff7f0e", "#9467bd"]

        # Reduce width by 1/5 and increase height by 30%
        fig, axs = plt.subplots(4, 1, figsize=(8, 23.4), constrained_layout=True)

        # 1. Win rate
        wins = [results[ai]["wins"] for ai in ai_keys]
        bars1 = axs[0].bar(ai_labels, wins, width=0.8, color=subplot_colors[0])
        axs[0].set_title("Total Wins", fontsize=16, fontweight='bold')
        axs[0].set_ylabel("Wins", fontsize=12)
        axs[0].tick_params(axis='x', rotation=0, labelsize=10)
        axs[0].tick_params(axis='y', labelsize=10)
        axs[0].set_ylim(0, max(wins) * 1.15 if max(wins) > 0 else 1)
        for bar in bars1:
            height = bar.get_height()
            axs[0].text(bar.get_x() + bar.get_width()/2., height,
                    f'{int(height)}',
                    ha='center', va='bottom', fontsize=11)

        # 2. Average thinking time
        times = [np.mean(results[ai]["time"]) if results[ai]["time"] else 0 for ai in ai_keys]
        bars2 = axs[1].bar(ai_labels, times, width=0.8, color=subplot_colors[1])
        axs[1].set_title("Average Thinking Time", fontsize=16, fontweight='bold')
        axs[1].set_ylabel("Seconds", fontsize=12)
        axs[1].tick_params(axis='x', rotation=0, labelsize=10)
        axs[1].tick_params(axis='y', labelsize=10)
        axs[1].set_ylim(0, max(times) * 1.15 if max(times) > 0 else 1)
        for bar in bars2:
            height = bar.get_height()
            axs[1].text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.3f}s',
                    ha='center', va='bottom', fontsize=11)

        # 3. Average corners captured
        corners = [np.mean(results[ai]["corners"]) if results[ai]["corners"] else 0 for ai in ai_keys]
        bars3 = axs[2].bar(ai_labels, corners, width=0.8, color=subplot_colors[2])
        axs[2].set_title("Average Corners Captured", fontsize=16, fontweight='bold')
        axs[2].set_ylabel("Corners", fontsize=12)
        axs[2].tick_params(axis='x', rotation=0, labelsize=10)
        axs[2].tick_params(axis='y', labelsize=10)
        axs[2].set_ylim(0, max(corners) * 1.15 if max(corners) > 0 else 1)
        for bar in bars3:
            height = bar.get_height()
            axs[2].text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.2f}',
                    ha='center', va='bottom', fontsize=11)

        # 4. Average mobility (number of moves available)
        mobility = [np.mean(results[ai]["mobility"]) if results[ai]["mobility"] else 0 for ai in ai_keys]
        bars4 = axs[3].bar(ai_labels, mobility, width=0.8, color=subplot_colors[3])
        axs[3].set_title("Average Mobility (Moves Available)", fontsize=16, fontweight='bold')
        axs[3].set_ylabel("Moves", fontsize=12)
        axs[3].tick_params(axis='x', rotation=0, labelsize=10)
        axs[3].tick_params(axis='y', labelsize=10)
        axs[3].set_ylim(0, max(mobility) * 1.15 if max(mobility) > 0 else 1)
        for bar in bars4:
            height = bar.get_height()
            axs[3].text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.2f}',
                    ha='center', va='bottom', fontsize=11)

        # No global title
        # Add explanatory legend at the bottom
        fig.text(0.5, 0.01,
            "Random: Random moves | Medium: Weighted heuristic | Hard: Advanced heuristic | "
            "Othelai: New AI from AI.py | NTest: Mobility-based AI",
            ha='center', va='center', fontsize=13, color="#444444")

        plt.savefig("benchmark.png", bbox_inches='tight')
        plt.show()

if __name__ == "__main__":
    benchmark = OthelloBenchmark()
    results = benchmark.run_benchmark(num_games=10)
    benchmark.plot_results(results)
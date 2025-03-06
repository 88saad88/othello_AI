import math

class Othello:
    def __init__(self):
        self.board = [[' ' for _ in range(8)] for _ in range(8)]
        self.board[3][3] = self.board[4][4] = 'W'
        self.board[3][4] = self.board[4][3] = 'B'
        self.current_player = 'B'
        self.pieces_count = 4  # Compteur initial de pions

    def print_board(self):
        print('  ' + ' '.join(map(str, range(8))))
        for i, row in enumerate(self.board):
            print(chr(65 + i), ' '.join(row))

    def is_valid_move(self, row, col):
        if self.board[row][col] != ' ':
            return False
        opponent = 'W' if self.current_player == 'B' else 'B'
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]
        valid = False
        for dr, dc in directions:
            r, c = row + dr, col + dc
            if 0 <= r < 8 and 0 <= c < 8 and self.board[r][c] == opponent:
                while 0 <= r < 8 and 0 <= c < 8:
                    r += dr
                    c += dc
                    if not (0 <= r < 8 and 0 <= c < 8):
                        break
                    if self.board[r][c] == self.current_player:
                        valid = True
                        break
                    if self.board[r][c] == ' ':
                        break
        return valid

    def make_move(self, row, col):
        if not self.is_valid_move(row, col):
            return False
        
        self.board[row][col] = self.current_player
        self.pieces_count += 1  # Incrémente le compteur de pions
        opponent = 'W' if self.current_player == 'B' else 'B'
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1), 
                     (-1, -1), (-1, 1), (1, -1), (1, 1)]
        
        for dr, dc in directions:
            r, c = row + dr, col + dc
            to_flip = []
            
            # Vérifie la direction pour les pions à retourner
            while 0 <= r < 8 and 0 <= c < 8:
                if self.board[r][c] == opponent:
                    to_flip.append((r, c))
                    r += dr
                    c += dc
                elif self.board[r][c] == self.current_player:
                    # Retourne les pions capturés
                    for flip_r, flip_c in to_flip:
                        self.board[flip_r][flip_c] = self.current_player
                    break
                else:
                    break
            
        return True

    def has_valid_move(self):
        for i in range(8):
            for j in range(8):
                if self.is_valid_move(i, j):
                    return True
        return False

    def minimax(self, depth, maximizing_player):
        if depth == 0 or not self.has_valid_move():
            return self.evaluate_board()

        if maximizing_player:
            max_eval = -math.inf
            for move in self.get_all_valid_moves():
                self.make_move(*move)
                eval = self.minimax(depth - 1, False)
                self.undo_move(*move)
                max_eval = max(max_eval, eval)
            return max_eval
        else:
            min_eval = math.inf
            for move in self.get_all_valid_moves():
                self.make_move(*move)
                eval = self.minimax(depth - 1, True)
                self.undo_move(*move)
                min_eval = min(min_eval, eval)
            return min_eval

    def get_all_valid_moves(self):
        valid_moves = []
        for i in range(8):
            for j in range(8):
                if self.is_valid_move(i, j):
                    valid_moves.append((i, j))
        return valid_moves

    def evaluate_board(self):
        black = sum(row.count('B') for row in self.board)
        white = sum(row.count('W') for row in self.board)
        return black - white

    def undo_move(self, row, col):
        self.board[row][col] = ' '
        opponent = 'W' if self.current_player == 'B' else 'B'
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1), 
                     (-1, -1), (-1, 1), (1, -1), (1, 1)]
        
        for dr, dc in directions:
            r, c = row + dr, col + dc
            to_flip = []
            
            while 0 <= r < 8 and 0 <= c < 8 and self.board[r][c] == opponent:
                to_flip.append((r, c))
                r += dr
                c += dc
                if not (0 <= r < 8 and 0 <= c < 8):
                    break
                if self.board[r][c] == self.current_player:
                    for flip_r, flip_c in to_flip:
                        self.board[flip_r][flip_c] = opponent

    def ai_move(self):
        best_score = -math.inf
        best_move = None
        opponent = 'W' if self.current_player == 'B' else 'B'
        
        # Vérifie d'abord si l'IA a des mouvements valides
        valid_moves = self.get_all_valid_moves()
        if not valid_moves:
            return False
        
        # Trouve le meilleur coup
        for move in valid_moves:
            row, col = move
            # Sauvegarde l'état actuel
            board_copy = [row[:] for row in self.board]
            current_player = self.current_player
            
            # Fait le mouvement
            if self.make_move(row, col):
                score = self.minimax(2, False)  # Réduit la profondeur à 2 pour plus de stabilité
                if score > best_score:
                    best_score = score
                    best_move = move
            
            # Restaure l'état
            self.board = board_copy
            self.current_player = current_player
        
        # Effectue le meilleur mouvement trouvé
        if best_move:
            row, col = best_move
            return self.make_move(row, col)
        return False

    def is_game_over(self):
        # Le jeu est terminé si le plateau est plein
        if self.pieces_count >= 64:
            return True
        
        # Vérifie si l'un des joueurs peut jouer
        current_player = self.current_player
        
        # Vérifie pour le joueur actuel
        has_moves = self.has_valid_move()
        
        # Change de joueur pour vérifier l'autre joueur
        self.current_player = 'W' if self.current_player == 'B' else 'B'
        opponent_has_moves = self.has_valid_move()
        
        # Restaure le joueur actuel
        self.current_player = current_player
        
        # Le jeu est terminé si aucun joueur ne peut jouer
        if not has_moves and not opponent_has_moves:
            return True
            
        return False

    def play_game(self):
        while True:
            self.print_board()
            
            # Vérifie si le jeu est terminé
            if self.is_game_over():
                print("Game Over!")
                self.count_score()
                break

            # Vérifie si le joueur actuel peut jouer
            if not self.has_valid_move():
                opponent = 'W' if self.current_player == 'B' else 'B'
                print(f"No valid moves for {self.current_player}. Passing to {opponent}")
                self.current_player = opponent
                # Vérifie si l'autre joueur peut jouer
                if not self.has_valid_move():
                    print("No valid moves for either player. Game Over!")
                    self.count_score()
                    break
                continue

            if self.current_player == 'B':
                print(f"Current player: {self.current_player}")
                try:
                    row = int(input("Enter row (0-7): "))
                    col = int(input("Enter column (0-7): "))
                    if 0 <= row < 8 and 0 <= col < 8:
                        if self.make_move(row, col):
                            self.current_player = 'W'
                            continue
                    print("Invalid move, try again!")
                except ValueError:
                    print("Please enter valid numbers!")
            else:
                print("AI is thinking...")
                if self.ai_move():
                    self.current_player = 'B'
                else:
                    print("AI has no valid moves")
                    self.current_player = 'B'

    def count_score(self):
        black = sum(row.count('B') for row in self.board)
        white = sum(row.count('W') for row in self.board)
        print(f"Final Score - Black: {black} White: {white}")
        if black > white:
            print("Black wins!")
        elif white > black:
            print("White wins!")
        else:
            print("It's a tie!")

if __name__ == "__main__":
    game = Othello()
    game.play_game()
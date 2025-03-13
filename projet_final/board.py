"""
Logique du jeu Othello et règles
"""
from copy import deepcopy
from config import BLACK, WHITE, EMPTY, BOARD_SIZE, INITIAL_STONES
import copy

class Board:
    """Gère la logique du jeu et les règles d'Othello"""
    
    def __init__(self):
        """Initialise un nouveau plateau de jeu"""
        self.board = [[EMPTY for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]
        self.valid_moves = []
        
        # Placement des pions initiaux
        for (row, col), color in INITIAL_STONES:
            self.board[row][col] = color

    def copy(self):
        """
        Create a deep copy of the board
        Returns:
            Board: A new board instance with the same state
        """
        new_board = Board()
        new_board.board = copy.deepcopy(self.board)
        return new_board
    
    def get_valid_moves(self, color):
        """Retourne les coups valides pour la couleur donnée"""
        other_color = WHITE if color == BLACK else BLACK
        
        valid_moves = []
        
        for i in range(BOARD_SIZE):
            for j in range(BOARD_SIZE):
                if self.board[i][j] == color:
                    valid_moves.extend(self.lookup(i, j, color))
        
        # Supprimer les doublons
        valid_moves = list(set(valid_moves))
        self.valid_moves = valid_moves
        return valid_moves
    
    def lookup(self, row, col, color):
        """Recherche les coups valides dans les 8 directions à partir de (row, col)"""
        other_color = WHITE if color == BLACK else BLACK
        places = []
        
        # Vérifier dans les 8 directions
        for direction in range(1, 9):
            places.append(self.check_direction(row, col, direction, other_color))
        
        # Filtrer les résultats None
        return [place for place in places if place is not None]
    
    def check_direction(self, row, col, direction, other_color):
        """Vérifie dans une direction spécifique pour un coup valide"""
        # Définir les incréments selon la direction (1=Nord, 2=Nord-Est, etc.)
        row_inc, col_inc = self.get_direction_increments(direction)
        
        # Vérifier s'il y a des pions adverses à capturer
        r, c = row + row_inc, col + col_inc
        if not (0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE and self.board[r][c] == other_color):
            return None
        
        # Continuer dans cette direction
        while 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE and self.board[r][c] == other_color:
            r += row_inc
            c += col_inc
        
        # Vérifier si on a atteint une case vide
        if 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE and self.board[r][c] == EMPTY:
            return (r, c)
        
        return None
    
    def get_direction_increments(self, direction):
        """Retourne les incréments de ligne et colonne pour une direction donnée"""
        increments = {
            1: (-1, 0),   # Nord
            2: (-1, 1),   # Nord-Est
            3: (0, 1),    # Est
            4: (1, 1),    # Sud-Est
            5: (1, 0),    # Sud
            6: (1, -1),   # Sud-Ouest
            7: (0, -1),   # Ouest
            8: (-1, -1)   # Nord-Ouest
        }
        return increments[direction]
    
    def apply_move(self, move, color):
        """Applique un coup et retourne les pions capturés"""
        if move not in self.valid_moves:
            return False
        
        self.board[move[0]][move[1]] = color
        
        # Capturer les pions dans toutes les directions
        for direction in range(1, 9):
            self.flip(direction, move, color)
        
        return True
    
    def flip(self, direction, position, color):
        """Capture les pions adverses dans la direction spécifiée"""
        row_inc, col_inc = self.get_direction_increments(direction)
        other_color = WHITE if color == BLACK else BLACK
        
        # Trouver les pions à capturer
        to_flip = []
        r, c = position[0] + row_inc, position[1] + col_inc
        
        # Vérifier s'il y a au moins un pion adverse adjacent
        if not (0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE and self.board[r][c] == other_color):
            return
        
        to_flip.append((r, c))
        r += row_inc
        c += col_inc
        
        # Continuer à chercher des pions adverses
        while 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE and self.board[r][c] == other_color:
            to_flip.append((r, c))
            r += row_inc
            c += col_inc
        
        # Vérifier si on trouve un pion de notre couleur à l'autre bout
        if 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE and self.board[r][c] == color:
            # Capturer tous les pions adverses trouvés
            for flip_r, flip_c in to_flip:
                self.board[flip_r][flip_c] = color
    
    def count_stones(self):
        """Compte le nombre de pions noirs, blancs et vides sur le plateau"""
        black_count = 0
        white_count = 0
        empty_count = 0
        
        for row in self.board:
            for cell in row:
                if cell == BLACK:
                    black_count += 1
                elif cell == WHITE:
                    white_count += 1
                else:
                    empty_count += 1
        
        return white_count, black_count, empty_count
    
    def game_ended(self):
        """Vérifie si la partie est terminée"""
        # La partie est terminée si aucun joueur ne peut jouer
        white_moves = self.get_valid_moves(WHITE)
        black_moves = self.get_valid_moves(BLACK)
        
        return len(white_moves) == 0 and len(black_moves) == 0
    
    def next_states(self, color):
        """Génère tous les états possibles après un coup de la couleur donnée"""
        valid_moves = self.get_valid_moves(color)
        for move in valid_moves:
            new_board = deepcopy(self)
            new_board.apply_move(move, color)
            yield new_board, move
    
    def get_winner(self):
        """Retourne le gagnant de la partie ou None en cas d'égalité"""
        white_count, black_count, _ = self.count_stones()
        
        if black_count > white_count:
            return BLACK
        elif white_count > black_count:
            return WHITE
        else:
            return None  # Match nul
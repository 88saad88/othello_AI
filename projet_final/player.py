"""
Classes des différents joueurs pour le jeu Othello
"""
import random
from config import BLACK, WHITE

class Player:
    """Classe de base pour tous les joueurs"""
    def __init__(self, color):
        self.color = color
        self.current_board = None
    
    def get_current_board(self, board):
        """Met à jour le plateau actuel"""
        self.current_board = board
    
    def get_move(self):
        """Méthode à implémenter par les sous-classes"""
        raise NotImplementedError("Cette méthode doit être implémentée par les sous-classes")

class Human(Player):
    """Joueur humain contrôlé par l'interface utilisateur"""
    def __init__(self, ui, color):
        super().__init__(color)
        self.ui = ui
    
    def get_move(self):
        """Attendre l'entrée de l'utilisateur via l'interface"""
        # Cette méthode est généralement vide car l'UI gère la saisie
        # et applique le coup directement au plateau
        return None

class RandomPlayer(Player):
    """Joueur qui choisit un coup aléatoire parmi les coups valides"""
    def get_move(self):
        """Choisit un coup aléatoire"""
        valid_moves = self.current_board.get_valid_moves(self.color)
        if valid_moves:
            return random.choice(valid_moves)
        return None

class Computer(Player):
    """Joueur IA basé sur l'algorithme Minimax avec élagage alpha-beta"""
    def __init__(self, color, level=2):
        super().__init__(color)
        self.level = level  # Niveau de difficulté (profondeur de recherche)
    
    def get_move(self):
        """Calcule le meilleur coup selon l'algorithme Minimax"""
        valid_moves = self.current_board.get_valid_moves(self.color)
        if not valid_moves:
            return None
        
        # Implémentation simple pour le moment, à remplacer par un vrai Minimax
        best_score = float('-inf')
        best_move = None
        
        for move in valid_moves:
            # Simulation du coup
            board_copy = self.current_board.copy()
            board_copy.apply_move(move, self.color)
            
            # Évaluation simple (à remplacer par une évaluation plus sophistiquée)
            score = self.evaluate_board(board_copy)
            
            if score > best_score:
                best_score = score
                best_move = move
        
        return best_move
    
    def evaluate_board(self, board):
        """Évalue la position du plateau pour le joueur actuel"""
        # Implémentation simple
        white_count, black_count, _ = board.count_stones()
        
        if self.color == BLACK:
            return black_count - white_count
        else:
            return white_count - black_count

class NeuralNetworkPlayer(Player):
    """Joueur IA basé sur un réseau de neurones CNN préentraîné"""
    def __init__(self, color):
        super().__init__(color)
        self.model = None
        self.load_model()
    
    def load_model(self):
        """Charge le modèle CNN préentraîné"""
        try:
            from tensorflow import keras
            self.model = keras.models.load_model('ai/neural/othello_model.h5')
        except ImportError:
            print("Tensorflow n'est pas disponible. L'IA neuronale ne fonctionnera pas.")
        except Exception as e:
            print(f"Erreur lors du chargement du modèle CNN: {e}")
    
    def get_move(self):
        """Prédit le meilleur coup avec le modèle CNN"""
        if self.model is None:
            # Fallback sur une stratégie aléatoire si le modèle n'est pas disponible
            return RandomPlayer(self.color).get_move()
        
        valid_moves = self.current_board.get_valid_moves(self.color)
        if not valid_moves:
            return None
        
        # Conversion du plateau en format approprié pour le CNN
        board_state = self.prepare_input(self.current_board)
        
        # Prédiction des scores pour chaque position
        predictions = self.model.predict(board_state)
        
        # Filtrer les mouvements valides et choisir le meilleur
        best_score = float('-inf')
        best_move = None
        
        for move in valid_moves:
            row, col = move
            score = predictions[0][row * 8 + col]
            if score > best_score:
                best_score = score
                best_move = move
        
        return best_move
    
    def prepare_input(self, board):
        """Prépare l'entrée pour le modèle CNN"""
        # Créer une représentation 3D du plateau (8x8x3)
        # - Canal 1: Pions du joueur actuel (1 si présent, 0 sinon)
        # - Canal 2: Pions de l'adversaire (1 si présent, 0 sinon)
        # - Canal 3: Cases vides (1 si vide, 0 sinon)
        import numpy as np
        
        board_array = np.zeros((1, 8, 8, 3), dtype=np.float32)
        other_color = WHITE if self.color == BLACK else BLACK
        
        for i in range(8):
            for j in range(8):
                cell = board.board[i][j]
                if cell == self.color:
                    board_array[0, i, j, 0] = 1
                elif cell == other_color:
                    board_array[0, i, j, 1] = 1
                else:  # EMPTY
                    board_array[0, i, j, 2] = 1
        
        return board_array
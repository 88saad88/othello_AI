"""
Configuration globale pour le jeu Othello
"""

# Couleurs des joueurs
BLACK = 1
WHITE = 2
EMPTY = 0

# Types de joueurs
HUMAN = 0
COMPUTER = 1  # Based on Minimax
RANDOM = 2    # Random player
NEURAL = 3    # Based on CNN

# Niveaux de difficulté
EASY = 1
MEDIUM = 2
HARD = 3
DEFAULT_LEVEL = MEDIUM

# Configuration du plateau
BOARD_SIZE = 8
INITIAL_STONES = [
    ((3, 3), WHITE), ((3, 4), BLACK),
    ((4, 3), BLACK), ((4, 4), WHITE)
]

# Constantes d'interface
FPS = 60
WINDOW_TITLE = "Othello Game"

# Thèmes de l'interface
THEMES = {
    'default': {
        'background': (40, 120, 80),
        'board': 'board.bmp',
        'button_bg': (104, 157, 113),
        'button_text': (255, 255, 255),
        'button_hover': (0, 128, 32),
        'black_piece': 'preta.bmp',
        'white_piece': 'branca.bmp',
        'tip': 'tip.bmp',
        'clear': 'nada.bmp'
    },
    'dark': {
        'background': (25, 25, 50),
        'board': 'board_black.bmp',
        'button_bg': (80, 80, 80),
        'button_text': (220, 220, 220),
        'button_hover': (100, 100, 100),
        'black_piece': 'black_black.bmp',
        'white_piece': 'blanc_black.bmp',
        'tip': 'tip_black.bmp',
        'clear': 'empty_black.bmp'
    },
    'wood': {
        'background': (193, 154, 107),
        'board': 'board_brown.bmp',
        'button_bg': (160, 82, 45),
        'button_text': (255, 250, 240),
        'button_hover': (205, 133, 63),
        'black_piece': 'ours.bmp',
        'white_piece': 'miel.bmp',
        'tip': 'tip_brown.bmp',
        'clear': 'empty_brown.bmp'
    }
}

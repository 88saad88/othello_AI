"""
Configuration file for Othello Game
"""

# Player colors
BLACK = 1
WHITE = 2

# Player types: to choose your opponent (computer = tree and neural = AI made by Louis
HUMAN = 0
COMPUTER = 1
RANDOM = 2
NEURAL = 3

"""
# game difficulty levels (for later!!)
EASY = 1
MEDIUM = 2
HARD = 3
DEFAULT_LEVEL = MEDIUM
"""


# board configuration
EMPTY = 0
BOARD_SIZE = 8
INITIAL_STONES = [
    ((3, 3), WHITE), ((3, 4), BLACK),
    ((4, 3), BLACK), ((4, 4), WHITE)
]

# UI Constants
FPS = 60
WINDOW_TITLE = "Othello Game"

"""
Othello Game Engine - Source Package

Ce package contient le moteur principal du jeu Othello et les modules audio.
"""

from .othello_engine import GameManager, Player, OthelloBoard

# Try to import C AI extension
try:
    from . import othello_ai  # Import from same package
    # Make it available as module-level import
    globals()['othello_ai'] = othello_ai
    print("✅ C AI extension loaded successfully")
except ImportError:
    print("⚠️ C AI extension not available - using Python fallback")
    othello_ai = None

__version__ = "1.0.0"
__author__ = "Othello Project Team"

__all__ = ["GameManager", "Player", "OthelloBoard", "othello_ai"] 
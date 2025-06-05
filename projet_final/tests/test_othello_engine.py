"""
Tests pour le moteur de jeu Othello
"""

import pytest
import sys
import os

# Ajouter le répertoire parent au path pour les imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.othello_engine import GameManager, Player, OthelloBoard


class TestOthelloBoard:
    """Tests pour la classe OthelloBoard"""
    
    def test_board_initialization(self):
        """Test l'initialisation du plateau"""
        board = OthelloBoard()
        
        # Vérifier les pièces initiales
        assert board.board[3][3] == Player.WHITE
        assert board.board[3][4] == Player.BLACK
        assert board.board[4][3] == Player.BLACK
        assert board.board[4][4] == Player.WHITE
        
        # Vérifier que les autres cases sont vides
        assert board.board[0][0] is None
        assert board.board[7][7] is None
    
    def test_valid_moves(self):
        """Test la détection des coups valides"""
        board = OthelloBoard()
        valid_moves = board.get_valid_moves(Player.BLACK)
        
        # Au début, Black devrait avoir 4 coups valides
        assert len(valid_moves) == 4
        
        # Vérifier quelques coups valides attendus
        expected_moves = [(2, 3), (3, 2), (4, 5), (5, 4)]
        for move in expected_moves:
            assert move in [(m.row, m.col) for m in valid_moves]
    
    def test_make_move(self):
        """Test l'exécution d'un coup"""
        board = OthelloBoard()
        initial_black_count = board.count_pieces(Player.BLACK)
        
        # Faire un coup valide
        success = board.make_move(2, 3, Player.BLACK)
        assert success
        
        # Vérifier que le nombre de pièces noires a augmenté
        assert board.count_pieces(Player.BLACK) > initial_black_count
        
        # Vérifier qu'une pièce est bien placée en (2, 3)
        assert board.board[2][3] == Player.BLACK
    
    def test_invalid_move(self):
        """Test qu'un coup invalide est rejeté"""
        board = OthelloBoard()
        
        # Essayer un coup invalide
        success = board.make_move(0, 0, Player.BLACK)
        assert not success
        
        # Vérifier que le plateau n'a pas changé
        assert board.board[0][0] is None


class TestGameManager:
    """Tests pour la classe GameManager"""
    
    def test_game_initialization(self):
        """Test l'initialisation du gestionnaire de jeu"""
        game = GameManager()
        state = game.get_game_state()
        
        assert state['current_player'] == 'B'
        assert state['scores']['B'] == 2
        assert state['scores']['W'] == 2
        assert not state['game_over']
    
    def test_make_move_notation(self):
        """Test l'exécution d'un coup avec notation"""
        game = GameManager()
        
        # Faire un coup valide avec notation
        result = game.make_move("D3", "B")
        assert result['success']
        
        # Vérifier que le score a changé
        state = game.get_game_state()
        assert state['scores']['B'] > 2
    
    def test_invalid_move_notation(self):
        """Test qu'un coup invalide est rejeté"""
        game = GameManager()
        
        # Essayer un coup invalide
        result = game.make_move("A1", "B")
        assert not result['success']
        assert 'error' in result
    
    def test_game_reset(self):
        """Test la remise à zéro du jeu"""
        game = GameManager()
        
        # Faire quelques coups
        game.make_move("D3", "B")
        game.make_move("C3", "W")
        
        # Remettre à zéro
        game.reset_game()
        
        # Vérifier que le jeu est revenu à l'état initial
        state = game.get_game_state()
        assert state['current_player'] == 'B'
        assert state['scores']['B'] == 2
        assert state['scores']['W'] == 2


if __name__ == "__main__":
    # Lancer les tests si le fichier est exécuté directement
    pytest.main([__file__, "-v"]) 
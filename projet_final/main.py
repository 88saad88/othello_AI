"""
Module principal pour le jeu Othello
Combine l'interface utilisateur avec la logique de jeu et l'IA
"""
import pygame
import sys
import time
import numpy as np
import os
from board import Board
from player import Human, Computer, NeuralNetworkPlayer, RandomPlayer
from ui.gui_pygame import Gui
from config import BLACK, WHITE, HUMAN, COMPUTER, NEURAL, RANDOM, EASY, MEDIUM, HARD, DEFAULT_LEVEL

class Game:
    """Classe principale du jeu Othello"""
    
    def __init__(self):
        """Initialise le jeu"""
        self.gui = Gui()
        self.board = Board()
        self.gui.game = self  # Référence circulaire pour l'UI
        self.player1 = None
        self.player2 = None
        self.now_playing = None
        self.difficulty = DEFAULT_LEVEL
    
    def start(self):
        """Démarre l'interface du jeu"""
        self.gui.show_menu(self.initialize_game)
    
    def initialize_game(self, player1_type, player2_type, difficulty=DEFAULT_LEVEL):
        """Initialise les joueurs et commence la partie"""
        # Sauvegarder la difficulté
        self.difficulty = difficulty
        
        # Créer les joueurs
        self.player1 = self.create_player(player1_type, BLACK, difficulty)
        self.player2 = self.create_player(player2_type, WHITE, difficulty)
        
        # Configuration initiale
        self.board = Board()
        self.now_playing = self.player1
        
        # Afficher le plateau initial
        self.gui.show_game()
        
        # Démarrer la boucle de jeu
        self.run_game_loop()
    
    def create_player(self, player_type, color, difficulty=DEFAULT_LEVEL):
        """Crée un joueur selon le type spécifié"""
        if player_type == HUMAN:
            return Human(self.gui, color)
        elif player_type == NEURAL:
            return NeuralNetworkPlayer(color)
        elif player_type == COMPUTER:
            return Computer(color, difficulty)
        elif player_type == RANDOM:
            return RandomPlayer(color)
        else:
            return RandomPlayer(color)
    
    def run_game_loop(self):
        """Boucle principale du jeu"""
        while not self.board.game_ended():
            # Récupérer les coups valides
            valid_moves = self.board.get_valid_moves(self.now_playing.color)
            
            # Mettre à jour l'affichage
            whites, blacks, _ = self.board.count_stones()
            self.gui.update(self.board.board, blacks, whites, self.now_playing.color)
            
            # Si aucun coup valide, passer au joueur suivant
            if not valid_moves:
                self.gui.show_message(f"Aucun coup valide pour le joueur {self.now_playing.color}. Tour passé.")
                self.switch_player()
                continue
            
            # Faire jouer le joueur actuel
            self.now_playing.get_current_board(self.board)
            
            if isinstance(self.now_playing, Human):
                # Pour un joueur humain, attendre un clic
                move = self.gui.get_mouse_input()
                
                # Vérifier si le coup est valide
                if move in valid_moves:
                    self.board.apply_move(move, self.now_playing.color)
                else:
                    continue  # Ignorer les clics invalides
            else:
                # Pour l'IA, calculer le coup et l'appliquer après une courte pause
                move = self.now_playing.get_move()
                if move:
                    self.gui.put_stone(move, self.now_playing.color)
                    time.sleep(0.5)  # Pause pour montrer le coup de l'IA
                    self.board.apply_move(move, self.now_playing.color)
            
            # Passer au joueur suivant
            self.switch_player()
        
        # Fin de la partie
        whites, blacks, _ = self.board.count_stones()
        self.gui.update(self.board.board, blacks, whites, self.now_playing.color)
        
        # Afficher le gagnant
        winner = self.board.get_winner()
        self.gui.show_winner(winner)
    
    def switch_player(self):
        """Change le joueur actuel"""
        if self.now_playing == self.player1:
            self.now_playing = self.player2
        else:
            self.now_playing = self.player1
    
    def restart(self):
        """Réinitialise le jeu"""
        pygame.quit()
        os.execv(sys.executable, ['python'] + sys.argv)

        '''self.board = Board()
        self.now_playing = self.player1
        whites, blacks, _ = self.board.count_stones()
        self.gui.update(self.board.board, blacks, whites, self.now_playing.color)'''

def main():
    """Fonction principale"""
    game = Game()
    game.start()

if __name__ == "__main__":
    main()
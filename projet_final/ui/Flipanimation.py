""" Othello Flip Animation
"""

import pygame
import sys
from pygame.locals import *
import time
from config import BLACK, WHITE, DEFAULT_LEVEL, HUMAN, COMPUTER
import os
import pygame_menu
import logging
import random
import math
from board import Board


# Ajoutez cette classe pour gérer l'animation de retournement des pions
class FlipAnimation:
    def __init__(self, gui, pos, from_color, to_color):
        """
        Initialise une animation de retournement de pion
        gui: référence à l'objet GUI
        pos: position du pion (x, y)
        from_color: couleur de départ
        to_color: couleur d'arrivée
        """
        from config import BLACK, WHITE
        
        self.gui = gui
        self.pos = pos
        self.from_color = from_color
        self.to_color = to_color
        self.current_frame = 0
        self.animation_speed = 0.7
        self.is_animating = True
        
        # Chargement des images d'animation
        self.sprites = []
        
        # Déterminer le préfixe de l'animation selon le retournement (noir->blanc ou blanc->noir)
        
        if self.from_color==WHITE: 
            # Charger toutes les images d'animation
            for i in range(1, 20):  # Supposons 8 frames d'animation
                img_path = os.path.join("res", f"flip_w_to_b_{i}.png")
                frame = pygame.transform.scale(
                    pygame.image.load(img_path).convert_alpha(),
                    (gui.SQUARE_SIZE, gui.SQUARE_SIZE)
                )
                self.sprites.append(frame)
        
        elif self.from_color==BLACK:
             # Charger toutes les images d'animation
            for i in range(20,0,-1):  # Supposons 8 frames d'animation
                img_path = os.path.join("res", f"flip_w_to_b_{i}.png")
                frame = pygame.transform.scale(
                    pygame.image.load(img_path).convert_alpha(),
                    (gui.SQUARE_SIZE, gui.SQUARE_SIZE)
                )
                self.sprites.append(frame)
            
    
    def update(self):
        """Met à jour l'animation et retourne True si l'animation est terminée"""
        if not self.is_animating:
            return True
            
        self.current_frame += self.animation_speed
        
        # Si on arrive à la fin de l'animation
        if int(self.current_frame) >= len(self.sprites):
            self.is_animating = False
            return True
            
        return False
    
    def draw(self):
        """Dessine l'image courante de l'animation"""
        if not self.is_animating:
            return
            
        # Position sur l'écran (rappel : pos est en format logique, il faut la convertir en coordonnées d'écran)
        flip_pos = (self.pos[1], self.pos[0])  # Inverser les coordonnées comme dans put_stone
        x = flip_pos[0] * self.gui.SQUARE_SIZE + self.gui.BOARD[0]
        y = flip_pos[1] * self.gui.SQUARE_SIZE + self.gui.BOARD[1]
        
        # Récupérer l'image courante
        frame_index = int(self.current_frame)
        if frame_index < len(self.sprites):
            current_img = self.sprites[frame_index]
            
            # Calcul des offsets pour centrer l'image
            offset_x = (self.gui.SQUARE_SIZE - current_img.get_width()) // 2
            offset_y = (self.gui.SQUARE_SIZE - current_img.get_height()) // 2
            
            # Afficher l'image
            self.gui.screen.blit(current_img, (x - offset_x, y - offset_y))
            
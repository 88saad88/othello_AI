import time
import math
import pygame

# Créer un fichier flipanimation.py
class FlipAnimation:
    def __init__(self, gui, pos, from_color, to_color):
        self.gui = gui
        self.pos = pos
        self.from_color = from_color
        self.to_color = to_color
        self.progress = 0.0
        self.duration = 0.5  # Durée en secondes
        self.start_time = time.time()
        
    def update(self):
        """Met à jour l'animation et retourne True si elle est terminée"""
        elapsed = time.time() - self.start_time
        self.progress = min(elapsed / self.duration, 1.0)
        return self.progress >= 1.0
        
    def draw(self):
        """Dessine l'animation de retournement"""
        # Calculer la taille de la pièce en fonction de la progression
        scale_x = abs(math.cos(self.progress * math.pi))
        
        if scale_x > 0.01:
            # Dessiner la pièce d'origine qui rétrécit
            color_img = self.gui.black_img if self.from_color == 1 else self.gui.white_img
            scaled_img = pygame.transform.scale(
                color_img, 
                (int(self.gui.SQUARE_SIZE * scale_x), self.gui.SQUARE_SIZE)
            )
            pos = self.gui.get_square_rect(self.pos)
            center = pos.center
            self.gui.screen.blit(
                scaled_img, 
                scaled_img.get_rect(center=center)
            )
        
        if self.progress > 0.5 and scale_x < 0.99:
            # Dessiner la pièce de destination qui grandit
            next_color_img = self.gui.black_img if self.to_color == 1 else self.gui.white_img
            next_scale_x = abs(math.cos((1 - self.progress) * math.pi))
            next_scaled_img = pygame.transform.scale(
                next_color_img, 
                (int(self.gui.SQUARE_SIZE * next_scale_x), self.gui.SQUARE_SIZE)
            )
            self.gui.screen.blit(
                next_scaled_img, 
                next_scaled_img.get_rect(center=center)
            )
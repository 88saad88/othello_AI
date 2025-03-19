""" Othello game GUI
    Humberto Henrique Campos Pinheiro
"""

import pygame
import sys
from pygame.locals import *
import time
from config import BLACK, WHITE, DEFAULT_LEVEL, HUMAN, COMPUTER, EMPTY, BOARD_SIZE, THEMES, EASY, MEDIUM, HARD, RANDOM,NEURAL
import os
import pygame_menu
import logging
import random
import math
from board import Board
from .Flipanimation import FlipAnimation

logger = logging.getLogger('root')

class Gui:
    def __init__(self):
        """ Initializes graphics. """

        pygame.init()

        # colors
        self.BLACK = (0, 0, 0)
        self.BACKGROUND = (0, 0, 255)
        self.WHITE = (255, 255, 255)
        self.BLUE = (0, 0, 255)
        self.YELLOW = (128, 128, 0)
        self.GRAY = (128, 128, 128)

         # Nouveaux thèmes
        self.themes = {
            'default': {
                'background': (40,120,80),
                'board': 'board.bmp',
                'button_bg': (104,157,113),
                'button_text': (255, 255, 255),
                'button_hover': (0, 128, 32),
                'black_piece':'preta.bmp',
                'white_piece':'branca.bmp',
                'tip':'tip.bmp',
                'clear':'nada.bmp'
            },
            'dark': {
                'background': (25,25,50),
                'board': 'board_black.bmp',
                'button_bg': (80, 80, 80),
                'button_text': (220, 220, 220),
                'button_hover': (100, 100, 100),
                'black_piece':'black_black.bmp',
                'white_piece':'blanc_black.bmp',
                'tip':'tip_black.bmp',
                'clear':'empty_black.bmp'
            },
            'wood': {
                'background': (193,154,107),
                'board': 'board_brown.bmp',
                'button_bg': (160, 82, 45),
                'button_text': (255, 250, 240),
                'button_hover': (205, 133, 63),
                'black_piece':'ours.bmp',
                'white_piece':'miel.bmp',
                'tip':'tip_brown.bmp',
                'clear':'empty_brown.bmp'
            }
        }
        self.current_theme = 'default'
        self.BACKGROUND=self.themes[self.current_theme]['background']

        # display
        self.SCREEN_SIZE = (1000, 600)
        
        self.BOARD_SIZE = 560
        self.SQUARE_SIZE = 64
        self.BOARD_POS =((self.SCREEN_SIZE[0] - self.BOARD_SIZE) // 2 - 100, (self.SCREEN_SIZE[1] - self.BOARD_SIZE) // 2)
        self.BOARD = (144,44)
        self.screen = pygame.display.set_mode(self.SCREEN_SIZE)

        # Button dimensions
        self.BUTTON_WIDTH = 200
        self.BUTTON_HEIGHT = 40
        self.BUTTON_MARGIN = 15
        self.BUTTON_X = self.SCREEN_SIZE[0]-220

        # messages
        self.BLACK_LAB_POS = (self.BOARD_POS[0]-100, self.SCREEN_SIZE[1] / 3)
        self.WHITE_LAB_POS = (self.BOARD_POS[0]+self.BOARD_SIZE+15, self.SCREEN_SIZE[1] / 3)
        self.font = pygame.font.SysFont("Times New Roman", 22)
        self.scoreFont = pygame.font.SysFont("Serif", 58)
        self.buttonFont = pygame.font.SysFont("Arial", 20)

        # image files
        #self.board_img = pygame.transform.scale(pygame.image.load(os.path.join(
            #"res", "board.bmp")).convert(), (self.BOARD_SIZE, self.BOARD_SIZE))
        #self.black_img = pygame.transform.scale(pygame.image.load(os.path.join(
            #"res", "preta.bmp")).convert(), (self.SQUARE_SIZE, self.SQUARE_SIZE))
        #self.white_img = pygame.transform.scale(pygame.image.load(os.path.join(
            #"res", "branca.bmp")).convert(), (self.SQUARE_SIZE, self.SQUARE_SIZE))
        #self.tip_img = pygame.transform.scale(pygame.image.load(os.path.join("res",
                                                      #"tip.bmp")).convert(), (self.SQUARE_SIZE, self.SQUARE_SIZE))
        #self.clear_img = pygame.transform.scale(pygame.image.load(os.path.join("res",
                                                        #"nada.bmp")).convert(), (self.SQUARE_SIZE, self.SQUARE_SIZE))
        self.fete_img = pygame.transform.scale(pygame.image.load(os.path.join(
            "res", "fete.bmp")).convert(), (self.SCREEN_SIZE[0], self.SCREEN_SIZE[1]))
        
        # État des options
        self.show_valid_moves_enabled = False
        
        self.previous_valid_moves=[]
        
        self.load_theme_images()
        
        # Création des boutons
        self.buttons = self.create_buttons()
        
        # Liste pour stocker les animations en cours
        self.active_animations = []
        
        # Horloge pour contrôler les FPS des animations
        self.clock = pygame.time.Clock()

        
        self.has_animation_images = False
        self.voice_control_active = False

        # Tentez de charger une image de test pour voir si les animations sont disponibles
        try:
            test_img = pygame.image.load(os.path.join("res", "flip_w_to_b_1.png"))
            self.has_animation_images = True
        except:
            print("Images d'animation non trouvées. Les pions seront retournés sans animation.")

    def show_menu(self, callback):
        # default game settings
        self.level = DEFAULT_LEVEL
        self.player1 = HUMAN
        self.player2 = COMPUTER
        
        # Créer un thème personnalisé avec la police 8-bit
        custom_theme = pygame_menu.themes.THEME_GREEN.copy()
        custom_theme.title_background_color=(0,128,32)
        
        custom_theme.title_font = pygame_menu.font.FONT_8BIT
        # Vous pouvez aussi ajuster la taille de la police si nécessaire
        custom_theme.title_font_size = 46

        self.menu = pygame_menu.Menu(height=300,
            width=400, title='Othello', theme=custom_theme)
        # Boutons pour les modes de jeu prédéfinis
        self.menu.add.label("Modes de jeu rapides:", font_size=20)
        
        # Humain vs Ordinateur (Facile)
        self.menu.add.button('Humain vs Ordinateur (Facile)', 
            lambda: callback(HUMAN, COMPUTER, EASY))
        
        # Humain vs Ordinateur (Moyen)
        self.menu.add.button('Humain vs Ordinateur (Moyen)', 
            lambda: callback(HUMAN, COMPUTER, MEDIUM))
        
        # Humain vs Ordinateur (Difficile)
        self.menu.add.button('Humain vs Ordinateur (Difficile)', 
            lambda: callback(HUMAN, COMPUTER, HARD))
        
        # Humain vs Humain
        self.menu.add.button('Humain vs Humain', 
            lambda: callback(HUMAN, HUMAN, MEDIUM))
        
        # Ordinateur vs Ordinateur
        self.menu.add.button('Ordinateur vs Ordinateur', 
            lambda: callback(COMPUTER, COMPUTER, MEDIUM))
        
        # Jouer avec les paramètres personnalisés
        self.menu.add.button('Jouer avec paramètres personnalisés', 
            lambda: callback(self.player1_type, self.player2_type, self.difficulty))
            
            
        self.menu.mainloop(self.screen)

    def set_player_1(self, value, player):
        logger.debug('value:%s, player:%s', value, player)
        self.player1 = [0, HUMAN, COMPUTER][player]

    def set_player_2(self, value, player):
        logger.debug('value:%s, player:%s', value, player)
        self.player2 = [0, HUMAN, COMPUTER][player]

    def reset_menu(self):
        self.menu.disable()
        self.menu.reset(1)

    def set_difficulty(self, value, difficulty):
        self.level = difficulty
        
    def show_winner(self, player_color):
            # Préparation du texte de victoire
            font = pygame.font.SysFont("Courier New", 34)
            if player_color == WHITE:
                msg = font.render("White player wins", True, self.WHITE)
            elif player_color == BLACK:
                msg = font.render("Black player wins", True, self.WHITE)
            else:
                msg = font.render("Tie !", True, self.WHITE)
            
            # Animation simple: faire apparaître progressivement le message
            overlay = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
            
            # Animation pendant 2 secondes
            start_time = time.time()
            duration = 2.0  # secondes
            
            while time.time() - start_time < duration:
                # Calculer l'opacité basée sur le temps écoulé
                progress = (time.time() - start_time) / duration
                opacity = int(255 * progress)
                
                # Dessiner le fond
                self.screen.blit(self.fete_img,(0,0))  # Utiliser la couleur de fond du thème actuel
                
                # Dessiner un overlay semi-transparent
                overlay.fill((0, 0, 0, min(180, opacity)))
                self.screen.blit(overlay, (0, 0))
                
                # Dessiner des confettis ou des étoiles si vous le souhaitez
                for i in range(20):
                    x = random.randint(0, self.screen.get_width())
                    y = random.randint(0, self.screen.get_height())
                    size = random.randint(2, 8)
                    color = (random.randint(50, 255), random.randint(50, 255), random.randint(50, 255))
                    pygame.draw.circle(self.screen, color, (x, y), size)
                
                # Faire "pulser" le texte
                scale = 1.0 + 0.1 * math.sin(progress * 10)
                scaled_msg = pygame.transform.scale(msg, 
                                                   (int(msg.get_width() * scale), 
                                                    int(msg.get_height() * scale)))
                
                # Afficher le message
                self.screen.blit(
                    scaled_msg, scaled_msg.get_rect(
                        centerx=self.screen.get_width() / 2, centery=150))
                
                pygame.display.flip()
                pygame.time.delay(30)  # Contrôle la vitesse de l'animation
            
            # Garder l'écran de victoire affiché jusqu'à ce que l'utilisateur agisse
            waiting = True
            while waiting:
                for event in pygame.event.get():
                    if event.type == QUIT:
                        sys.exit(0)
                    elif event.type == KEYDOWN or event.type == MOUSEBUTTONDOWN:
                        waiting = False

    def create_buttons(self):
        """Crée les boutons de l'interface"""
        buttons = []
        y_pos = 330
        button_configs = [
            ("Vocal Control", self.toggle_voice_control),
            ("Toggle Moves", self.toggle_valid_moves),
            ("New Game", self.new_game),
            ("Change Theme", self.change_theme),
            ("Quit", sys.exit)
        ]
        
        theme_colors=self.themes[self.current_theme]
        button_bg = theme_colors['button_bg']
        button_text = theme_colors['button_text']
        button_hover = theme_colors['button_hover']
        
        for text, callback in button_configs:
            button = {
                'rect': pygame.Rect(self.BUTTON_X, y_pos, self.BUTTON_WIDTH, self.BUTTON_HEIGHT),
                'text': text,
                'callback': callback,
                'color': button_bg,
                'text_color': button_text,
                'hover_color': button_hover
            }
            buttons.append(button)
            y_pos += self.BUTTON_HEIGHT + self.BUTTON_MARGIN
            
        return buttons
    
    def update_button_colors(self,theme):
        """Met à jour les couleurs des boutons selon le thème actuel"""
        for button in self.buttons:
            button['color'] = theme['button_bg']
            button['text_color'] = theme['button_text']
            button['hover_color'] = theme['button_hover']

    
    def draw_buttons(self):
        """Dessine les boutons sur l'écran"""
        mouse_pos = pygame.mouse.get_pos()
        
        for button in self.buttons:
            # Déterminer la couleur du bouton (normal ou survol)
            if button['rect'].collidepoint(mouse_pos):
                color = button['hover_color']
                self.hovered_button = button
            else:
                color = button['color']
                
            pygame.draw.rect(self.screen, color, button['rect'],border_radius=5)
            #pygame.draw.rect(self.screen, self.BLACK, button['rect'], border_radius=5)  # Bordure
            
            text = self.buttonFont.render(button['text'], True, button['text_color'])
            text_rect = text.get_rect(center=button['rect'].center)
            self.screen.blit(text, text_rect)

    def handle_button_click(self, pos):
        """Gère les clics sur les boutons"""
        for button in self.buttons:
            if button['rect'].collidepoint(pos):
                button['callback']()
                return True
        return False
        
    def toggle_valid_moves(self):
            """Active/désactive l'affichage des coups valides"""
            self.show_valid_moves_enabled = not self.show_valid_moves_enabled
            logger.debug('Toggle valid moves: %s', self.show_valid_moves_enabled)
            
            if not self.show_valid_moves_enabled:
                # Clear previous valid move indicators
                board_copy = [row[:] for row in self.board] if hasattr(self, 'board') else None
                for move in self.previous_valid_moves:
                    self.clear_square(move)
                    # If there was actually a piece at this position, redraw it
                    if board_copy and board_copy[move[0]][move[1]] != 0:
                        self.put_stone(move, board_copy[move[0]][move[1]])
                        
            if self.show_valid_moves_enabled :
                valid_moves = self.game.board.get_valid_moves(self.game.now_playing.color)
                self.show_valid_moves(valid_moves)
            
            # Force une mise à jour de l'affichage avec le plateau actuel
            if hasattr(self, 'board') and hasattr(self, 'blacks') and hasattr(self, 'whites') and hasattr(self, 'current_player_color'):
                self.update(self.board, self.blacks, self.whites, self.current_player_color)
                
                
    def toggle_voice_control(self):
        """Active/désactive le contrôle vocal"""
        self.voice_control_active = not self.voice_control_active
        
        if self.voice_control_active:
            # Visual feedback that voice control is active
            self.buttons[1]['text'] = "Voice: ON"
            self.buttons[1]['color'] = (0, 200, 0)  # Green when active
            
            # Start your existing voice recognition function here
            # Example: self.start_voice_recognition()
            
            print("Voice control activated")
        else:
            # Visual feedback that voice control is inactive
            self.buttons[1]['text'] = "Voice Control"
            self.buttons[1]['color'] = self.themes[self.current_theme]['button_bg']
            
            # Stop your existing voice recognition function here
            # Example: self.stop_voice_recognition()
            
            print("Voice control deactivated")
    
    def new_game(self):
        """Réinitialise le jeu"""
        self.game.restart()
        
        
        
    def load_theme_images(self):
            """Charge les images selon le thème actuel"""
            theme = self.themes[self.current_theme]
            
            # Chargement des images
            self.board_img = pygame.transform.scale(pygame.image.load(os.path.join(
                "res", theme['board'])).convert(), (self.BOARD_SIZE, self.BOARD_SIZE))
            
            self.black_img = pygame.transform.scale(pygame.image.load(os.path.join(
                "res", theme['black_piece'])).convert(), (self.SQUARE_SIZE, self.SQUARE_SIZE))
            
            self.white_img = pygame.transform.scale(pygame.image.load(os.path.join(
                "res", theme['white_piece'])).convert(), (self.SQUARE_SIZE, self.SQUARE_SIZE))
            
            self.tip_img = pygame.transform.scale(pygame.image.load(os.path.join(
                "res", theme['tip'])).convert(), (self.SQUARE_SIZE, self.SQUARE_SIZE))
            
            # L'image 'clear' est toujours la même
            self.clear_img = pygame.transform.scale(pygame.image.load(os.path.join(
                "res", theme['clear'])).convert(), (self.SQUARE_SIZE, self.SQUARE_SIZE))    
        

    def change_theme(self):
        """Change le thème du jeu"""
        board_copy = [row[:] for row in self.board] if hasattr(self, 'board') else None
        themes = list(self.themes.keys())
        current_index = themes.index(self.current_theme)
        next_index = (current_index + 1) % len(themes)
        self.current_theme = themes[next_index]
        
        # Mise à jour du thème
        theme = self.themes[self.current_theme]
        self.BACKGROUND = theme['background']
        self.load_theme_images()
        
        self.update_button_colors(theme)
        
        self.draw_buttons()
        
        # Rafraîchir l'affichage
        self.background = pygame.Surface(self.screen.get_size()).convert()
        self.background.fill(self.BACKGROUND)
        self.score_size = 50
        self.score1 = pygame.Surface((self.score_size, self.score_size))
        self.score2 = pygame.Surface((self.score_size, self.score_size))
        self.screen.blit(self.background, (0, 0), self.background.get_rect())
        self.screen.blit(self.board_img, self.BOARD_POS,
                         self.board_img.get_rect())
        
        self.draw_buttons()
        
        for i in range(8):
            for j in range (8):
                if board_copy[i][j] != 0:
                    self.put_stone((i,j), board_copy[i][j])
                    
        if self.show_valid_moves_enabled:
            valid_moves = self.game.board.get_valid_moves(self.game.now_playing.color)
            self.show_valid_moves(valid_moves)
            

    def show_game(self):
        """ Game screen. """
        self.reset_menu()

        # draws initial screen
        self.background = pygame.Surface(self.screen.get_size()).convert()
        self.background.fill(self.BACKGROUND)
        self.score_size = 50
        self.score1 = pygame.Surface((self.score_size, self.score_size))
        self.score2 = pygame.Surface((self.score_size, self.score_size))
        self.screen.blit(self.background, (0, 0), self.background.get_rect())
        self.screen.blit(self.board_img, self.BOARD_POS,
                         self.board_img.get_rect())
        
        # Draw buttons
        self.draw_buttons()
        
        if self.show_valid_moves_enabled:
            valid_moves = self.game.board.get_valid_moves(self.game.now_playing.color)
            self.show_valid_moves(valid_moves)

        self.put_stone((3, 3), WHITE)
        self.put_stone((4, 4), WHITE)
        self.put_stone((3, 4), BLACK)
        self.put_stone((4, 3), BLACK)
        pygame.display.flip()

    def put_stone(self, pos, color):
        """ draws piece with given position and color """
        if pos == None:
            return

        # flip orientation (because xy screen orientation)
        pos = (pos[1], pos[0])

        if color == BLACK:
            img = self.black_img
        elif color == WHITE:
            img = self.white_img
        else:
            img = self.tip_img

        square_x = pos[0] * self.SQUARE_SIZE + self.BOARD[0]
        square_y = pos[1] * self.SQUARE_SIZE + self.BOARD[1]
        
        offset_x=(self.SQUARE_SIZE - img.get_width())//2
        offset_y=(self.SQUARE_SIZE - img.get_height())//2
        
        x=square_x-offset_x
        y=square_y-offset_y

        self.screen.blit(img, (x, y), img.get_rect())
        pygame.display.flip()

    def clear_square(self, pos):
        """ Puts in the given position a background image, to simulate that the
        piece was removed.
        """
        # flip orientation
        pos = (pos[1], pos[0])

        x = pos[0] * self.SQUARE_SIZE + self.BOARD[0]
        y = pos[1] * self.SQUARE_SIZE + self.BOARD[1]
        self.screen.blit(self.clear_img, (x, y), self.clear_img.get_rect())
        pygame.display.flip()
        
    def flip_piece(self, pos, from_color, to_color):
        """ Démarre une animation de retournement pour la pièce à la position donnée """
        # Créer une nouvelle animation
        animation = FlipAnimation(self, pos, from_color, to_color)
        # L'ajouter à la liste des animations actives
        self.active_animations.append((pos, animation))
    
    def update_animations(self):
        """ Met à jour toutes les animations actives """
        # Liste des animations terminées à supprimer
        completed = []
        
        # Mettre à jour chaque animation
        for pos, animation in self.active_animations:
            if animation.update():
                # Si l'animation est terminée, on la marque pour suppression
                completed.append((pos, animation))
                # Et on affiche le pion final
                self.put_stone(pos, animation.to_color)
            else:
                # Sinon on dessine l'animation
                animation.draw()
        
        # Supprimer les animations terminées
        for item in completed:
            self.active_animations.remove(item)
        
        # Mettre à jour l'écran si des animations sont en cours
        if self.active_animations:
            pygame.display.flip()
            # Limiter le framerate
            self.clock.tick(60)
        
        # Retourner True s'il reste des animations en cours
        return len(self.active_animations) > 0

    def get_mouse_input(self):
        """ Get place clicked by mouse """
        # Mettre à jour les animations en cours
        while self.active_animations:
            has_active = self.update_animations()
        while True:
            '''if self.gui.voice_control_active:
                # Get move from your existing voice recognition system
                voice_move = self.check_for_voice_command()  # Your existing function
                if voice_move:
                    return voice_move'''
            for event in pygame.event.get():
                if event.type == MOUSEBUTTONDOWN:
                    (mouse_x, mouse_y) = pygame.mouse.get_pos()
                    
                    # Vérifie si un bouton a été cliqué
                    if self.handle_button_click((mouse_x, mouse_y)):
                        continue

                    # click was out of board, ignores
                    if mouse_x > self.BOARD_SIZE + self.BOARD[0] or \
                       mouse_x < self.BOARD[0] or \
                       mouse_y > self.BOARD_SIZE + self.BOARD[1] or \
                       mouse_y < self.BOARD[1]:
                        continue

                    # find place
                    position = ((mouse_x - self.BOARD[0]) // self.SQUARE_SIZE), \
                               ((mouse_y - self.BOARD[1]) // self.SQUARE_SIZE)
                    # flip orientation
                    position = (position[1], position[0])
                    return position

                elif event.type == QUIT:
                    sys.exit(0)

         # Mise à jour continue des boutons (pour l'effet de survol)
            self.screen.blit(self.background, (self.BUTTON_X, 0), 
                             pygame.Rect(self.BUTTON_X, 0, self.SCREEN_SIZE[0] - self.BUTTON_X, self.SCREEN_SIZE[1]))
            self.draw_buttons()
            pygame.display.update(pygame.Rect(self.BUTTON_X, 0, 
                                              self.SCREEN_SIZE[0] - self.BUTTON_X, self.SCREEN_SIZE[1]))
                                              
            # Mettre à jour les animations en cours
            if self.active_animations:
                self.update_animations()

            time.sleep(.05)

    def show_valid_moves(self, valid_moves):
        # Create a copy of the board state before clearing previous valid moves
        board_copy = [row[:] for row in self.board] if hasattr(self, 'board') else None
        
        # Clear previous valid move indicators
        for move in self.previous_valid_moves:
            self.clear_square(move)
            # If there was actually a piece at this position, redraw it
            if board_copy and board_copy[move[0]][move[1]] != 0:
                self.put_stone(move, board_copy[move[0]][move[1]])
        
        # Show new valid moves
        for move in valid_moves:
            # Only show valid move indicator if there's no actual piece there
            if not board_copy or board_copy[move[0]][move[1]] == 0:
                self.put_stone(move, 'tip')
        
        self.previous_valid_moves = valid_moves
        
        
    def draw_score_progress_bar(self, blacks, whites):
        """
        Dessine une barre de progression représentant le score de chaque joueur
        
        :param blacks: Nombre de pièces noires
        :param whites: Nombre de pièces blanches
        """
        # Définir la position et la taille de la barre
        bar_width = 560
        bar_height = 20
        bar_x = self.BOARD_POS[0]
        bar_y = self.BOARD_POS[1] + self.BOARD_SIZE + 8

        # Calculer le pourcentage
        total_pieces = blacks + whites
        black_percentage = blacks / total_pieces if total_pieces > 0 else 0.5
        white_percentage = whites / total_pieces if total_pieces > 0 else 0.5

        # Dessiner le fond de la barre
        pygame.draw.rect(self.screen, self.GRAY, 
                         (bar_x, bar_y, bar_width, bar_height), 
                         border_radius=5)

        # Dessiner la partie noire de la barre
        pygame.draw.rect(self.screen, self.BLACK, 
                         (bar_x, bar_y, int(bar_width * black_percentage), bar_height), 
                         border_radius=5)

        # Dessiner la partie blanche de la barre
        pygame.draw.rect(self.screen, self.WHITE, 
                         (bar_x + int(bar_width * black_percentage), bar_y, 
                          int(bar_width * white_percentage), bar_height), 
                         border_radius=5)
    
    

    def update(self, board, blacks, whites, current_player_color):
         # Sauvegarder l'ancien état du plateau si disponible
            old_board = None
            if hasattr(self, 'board'):
                old_board = [row[:] for row in self.board]
            
            # Sauvegarder les références pour les autres méthodes
            self.board = board
            self.blacks = blacks
            self.whites = whites
            self.current_player_color = current_player_color
            
            # Mettre à jour l'affichage du plateau
            if old_board:
                for i in range(8):
                    for j in range(8):
                        # Si la case a changé et n'est pas vide dans le nouvel état
                        if old_board[i][j] != board[i][j] and board[i][j] != 0:
                            # Si la case était vide avant et maintenant contient une pièce
                            if old_board[i][j] == 0 and board[i][j] != 0:
                                self.put_stone((i, j), board[i][j])
                            # Si la case contenait une pièce avant et maintenant contient une pièce de couleur différente
                            elif old_board[i][j] != 0 and board[i][j] != 0 and old_board[i][j] != board[i][j]:
                                self.flip_piece((i, j), old_board[i][j], board[i][j])
                            # Si la case contenait une pièce avant et maintenant est vide
                            elif old_board[i][j] != 0 and board[i][j] == 0:
                                self.clear_square((i, j))
                # Premier affichage, on place toutes les pièces sans animation
                for i in range(8):
                    for j in range(8):
                        if board[i][j] != 0:
                            self.put_stone((i, j), board[i][j])
            
            # Afficher les coups valides si activé
            if self.show_valid_moves_enabled:
                #current_player_c = current_player_color if (blacks==2 and whites== 2) else (current_player_color+1 if current_player_color==1 else 1)
                current_player_c=current_player_color
                valid_moves = self.game.board.get_valid_moves(current_player_c)
                logger.debug('current player color: %s', valid_moves)
                self.show_valid_moves(valid_moves)

            # Mise à jour des scores
            blacks_str = '%02d ' % int(blacks)
            whites_str = '%02d ' % int(whites)
            self.showScore(blacks_str, whites_str, current_player_color)
            self.draw_score_progress_bar(blacks, whites)
            self.draw_buttons()
            pygame.display.flip()
        

    def showScore(self, blackStr, whiteStr, current_player_color):
        black_background = self.BLACK
        white_background = self.WHITE
        
        # Position des cercles de score
        black_circle_center = (int(self.BLACK_LAB_POS[0])+40 , int(self.BLACK_LAB_POS[1])+40)
        white_circle_center = (int(self.WHITE_LAB_POS[0]) +40, int(self.WHITE_LAB_POS[1])+40)
        
        # Rayon du cercle
        circle_radius = 40
        
        # Dessiner les cercles de fond
        pygame.draw.circle(self.screen, black_background, black_circle_center, circle_radius)
        pygame.draw.circle(self.screen, white_background, white_circle_center, circle_radius)
        
        # Dessiner le texte des scores
        text = self.scoreFont.render(blackStr, True, self.WHITE)
        text2 = self.scoreFont.render(whiteStr, True, self.BLACK)
        
        # Positionner le texte au centre des cercles
        black_text_rect = text.get_rect(center=(int(self.BLACK_LAB_POS[0])+45 , int(self.BLACK_LAB_POS[1])+40))
        white_text_rect = text2.get_rect(center=(int(self.WHITE_LAB_POS[0]) +45, int(self.WHITE_LAB_POS[1])+40))
        
        # Afficher le texte
        self.screen.blit(text, black_text_rect)
        self.screen.blit(text2, white_text_rect)

        
        '''black_circle_center
        text = self.scoreFont.render(blackStr, True, self.BLACK,
                                     black_background)
        text2 = self.scoreFont.render(whiteStr, True, self.WHITE,
                                      white_background)
        self.screen.blit(text,
                         (self.BLACK_LAB_POS[0], self.BLACK_LAB_POS[1] + 40))
        self.screen.blit(text2,
                         (self.WHITE_LAB_POS[0], self.WHITE_LAB_POS[1] + 40))'''
                         

 
    def wait_quit(self):
        # wait user to close window
        for event in pygame.event.get():
            if event.type == QUIT:
                sys.exit(0)
            elif event.type == KEYDOWN:
                break
                
    # Ajoutez cette fonction à votre classe Gui sans remplacer get_mouse_input() existant
    def process_flip_animations(self):
        """Traite les animations de retournement en cours"""
        if not hasattr(self, 'active_animations'):
            return False
            
        # Liste des animations terminées à supprimer
        completed = []
        
        # S'il n'y a pas d'animations actives, sortir immédiatement
        if not self.active_animations:
            return False
        
        # Mettre à jour chaque animation
        for pos, animation in self.active_animations:
            if animation.update():
                # Si l'animation est terminée, on la marque pour suppression
                completed.append((pos, animation))
                # Et on affiche le pion final
                self.put_stone(pos, animation.to_color)
            else:
                # Sinon on dessine l'animation
                animation.draw()
        
        # Supprimer les animations terminées
        for item in completed:
            self.active_animations.remove(item)
        
        # Mettre à jour l'écran si des animations sont en cours
        if self.active_animations:
            pygame.display.flip()
            # Limiter le framerate
            self.clock.tick(60)
        
        # Retourner True s'il reste des animations en cours
        return len(self.active_animations) > 0



""" Othello game GUI
    Humberto Henrique Campos Pinheiro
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
        self.show_valid_moves_enabled = True
        
        self.previous_valid_moves=[]
        
        self.load_theme_images()
        
        # Création des boutons
        self.buttons = self.create_buttons()

    def show_menu(self, start_cb):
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

        self.menu = pygame_menu.Menu(300, 400, 'Othello',
                                     theme=custom_theme)
        self.menu.add_button('Play', lambda: start_cb(self.player1, self.player2, self.level))
        self.menu.add_selector('Difficulty: ', [['Medium', 2], ['Easy', 1], ('Hard', 3)],
                               onchange=self.set_difficulty)
        self.menu.add_selector('First player', [[HUMAN, 1] ,[COMPUTER, 2]],
                               onchange=self.set_player_1)
        self.menu.add_selector('Second player', [[COMPUTER, 2], [HUMAN, 1]],
                               onchange=self.set_player_2)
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
        y_pos = 375
        button_configs = [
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
            
            # Force une mise à jour de l'affichage avec le plateau actuel
            if hasattr(self, 'board') and hasattr(self, 'blacks') and hasattr(self, 'whites') and hasattr(self, 'current_player_color'):
                self.update(self.board, self.blacks, self.whites, self.current_player_color)

    def new_game(self):
        """Réinitialise le jeu"""
        self.show_game()
        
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
        self.show_game()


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

    def get_mouse_input(self):
        """ Get place clicked by mouse """
        while True:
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

    def update(self, board, blacks, whites, current_player_color):
         # Sauvegarde des références pour les autres méthodes
            self.board = board
            self.current_player_color = current_player_color
            
            # Mettre à jour l'affichage du plateau
            for i in range(8):
                for j in range(8):
                    if board[i][j] != 0:
                            self.put_stone((i, j), board[i][j])
            
            # Afficher les coups valides si activé
            if self.show_valid_moves_enabled:
                current_player_c = current_player_color if (blacks==2 and whites== 2) else (current_player_color+1 if current_player_color==1 else 1)
                valid_moves = self.game.board.get_valid_moves(current_player_c)
                logger.debug('current player color: %s', valid_moves)
                self.show_valid_moves(valid_moves)

            # Mise à jour des scores
            blacks_str = '%02d ' % int(blacks)
            whites_str = '%02d ' % int(whites)
            self.showScore(blacks_str, whites_str, current_player_color)
            self.draw_buttons()
            pygame.display.flip()

    def showScore(self, blackStr, whiteStr, current_player_color):
        black_background = self.YELLOW if current_player_color == WHITE else self.themes[self.current_theme]['background']
        white_background = self.YELLOW if current_player_color == BLACK else self.themes[self.current_theme]['background']
        text = self.scoreFont.render(blackStr, True, self.BLACK,
                                     black_background)
        text2 = self.scoreFont.render(whiteStr, True, self.WHITE,
                                      white_background)
        self.screen.blit(text,
                         (self.BLACK_LAB_POS[0], self.BLACK_LAB_POS[1] + 40))
        self.screen.blit(text2,
                         (self.WHITE_LAB_POS[0], self.WHITE_LAB_POS[1] + 40))

    def wait_quit(self):
        # wait user to close window
        for event in pygame.event.get():
            if event.type == QUIT:
                sys.exit(0)
            elif event.type == KEYDOWN:
                break


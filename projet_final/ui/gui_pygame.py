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
        
        # Reference to the game
        self.game = None

        # colors
        self.BLACK = (0, 0, 0)
        self.WHITE = (255, 255, 255)
        self.BLUE = (0, 0, 255)
        self.YELLOW = (128, 128, 0)
        self.GRAY = (128, 128, 128)

        # Utiliser les thèmes depuis config.py
        self.themes = THEMES
        self.current_theme = 'default'
        
        # Vérifier que le thème par défaut existe
        if self.current_theme not in self.themes:
            print(f"Thème par défaut '{self.current_theme}' non trouvé. Utilisation du premier thème disponible.")
            self.current_theme = list(self.themes.keys())[0]
            
        # Définir la couleur de fond à partir du thème actuel
        self.BACKGROUND = self.themes[self.current_theme]['background']

        # display
        self.SCREEN_SIZE = (1000, 600)
        
        self.BOARD_SIZE = 560
        self.SQUARE_SIZE = 64  # Adjust this to match the board size divided by 8
        
        # Center the board on screen
        self.BOARD_POS = ((self.SCREEN_SIZE[0] - self.BOARD_SIZE) // 2-100, (self.SCREEN_SIZE[1] - self.BOARD_SIZE) // 2)
        # Remove or update self.BOARD to match
        self.BOARD = (144,44)
        
        # Créer la fenêtre avec un titre
        self.screen = pygame.display.set_mode(self.SCREEN_SIZE)
        pygame.display.set_caption("Othello Game")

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
        try:
            self.fete_img = pygame.transform.scale(pygame.image.load(os.path.join(
                'res', 'fete.bmp')), (self.SCREEN_SIZE[0], self.SCREEN_SIZE[1]))
        except FileNotFoundError:
            print("Warning: fete.bmp not found in res directory")
            # Create a fallback surface
            self.fete_img = pygame.Surface(self.SCREEN_SIZE)
            self.fete_img.fill((0, 0, 100))  # Bleu foncé comme fond de fête
            
            # Ajouter quelques cercles colorés pour simuler des confettis
            for _ in range(50):
                x = random.randint(0, self.SCREEN_SIZE[0])
                y = random.randint(0, self.SCREEN_SIZE[1])
                radius = random.randint(5, 20)
                color = (random.randint(50, 255), random.randint(50, 255), random.randint(50, 255))
                pygame.draw.circle(self.fete_img, color, (x, y), radius)
        
        # État des options
        self.show_valid_moves_enabled = False
        
        self.previous_valid_moves = []
        
        # Charger les images du thème actuel
        self.load_theme_images()
        
        # Création des boutons
        self.buttons = self.create_buttons()
        
        # Liste pour stocker les animations en cours
        self.active_animations = []
        
        # Horloge pour contrôler les FPS des animations
        self.clock = pygame.time.Clock()

        self.show_hints = True  # Add this line to enable move hints
        self.valid_moves = []   # Add this to store valid moves
        self.player1_type = HUMAN
        self.player2_type = COMPUTER
        self.difficulty = EASY
        
        # Initialiser le fond
        self.background = pygame.Surface(self.screen.get_size()).convert()
        self.background.fill(self.BACKGROUND)
        self.score_size = 50
        self.score1 = pygame.Surface((self.score_size, self.score_size))
        self.score2 = pygame.Surface((self.score_size, self.score_size))

    def show_menu(self, callback):
        """Affiche le menu principal avec sélection des joueurs et de la difficulté"""
        MENU_WIDTH = 400
        MENU_HEIGHT = 500

        # Créer un thème personnalisé avec la police 8-bit
        custom_theme = pygame_menu.themes.THEME_GREEN.copy()
        custom_theme.title_background_color=(0,128,32)
        custom_theme.title_font = pygame_menu.font.FONT_8BIT
        # Vous pouvez aussi ajuster la taille de la police si nécessaire
        custom_theme.title_font_size = 46


        self.menu = pygame_menu.Menu(
            height=MENU_HEIGHT,
            width=MENU_WIDTH,
            title='Othello',
            theme=custom_theme
        )

        # Sélection du type de joueur pour les pions noirs (joueur 1)
        self.menu.add.selector('Joueur 1 (Noir):', 
            [('Humain', HUMAN), ('Ordinateur', COMPUTER), ('Aléatoire', RANDOM), ('IA Neuronale', NEURAL)],
            onchange=self.set_player1,
            default=0
        )
        
        # Sélection du type de joueur pour les pions blancs (joueur 2)
        self.menu.add.selector('Joueur 2 (Blanc):', 
            [('Humain', HUMAN), ('Ordinateur', COMPUTER), ('Aléatoire', RANDOM), ('IA Neuronale', NEURAL)],
            onchange=self.set_player2,
            default=1
        )
        
        # Sélection de la difficulté (pour les joueurs IA)
        self.menu.add.selector('Difficulté:', 
            [('Facile', EASY), ('Moyen', MEDIUM), ('Difficile', HARD)],
            onchange=self.set_difficulty,
            default=1  # Moyen par défaut
        )
        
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
        
        # Quitter
        self.menu.add.button('Quitter', pygame_menu.events.EXIT)

        self.menu.mainloop(self.screen)

    def set_player1(self, _, value):
        """Set player 1 type"""
        self.player1_type = value

    def set_player2(self, _, value):
        """Set player 2 type"""
        self.player2_type = value

    def set_player_1(self, value, player):
        logger.debug('value:%s, player:%s', value, player)
        self.player1 = [0, HUMAN, COMPUTER][player]

    def set_player_2(self, value, player):
        logger.debug('value:%s, player:%s', value, player)
        self.player2 = [0, HUMAN, COMPUTER][player]

    def reset_menu(self):
        self.menu.disable()
        self.menu.reset(1)

    def set_difficulty(self, _, difficulty):
        """Définit le niveau de difficulté de l'IA"""
        self.difficulty = difficulty
        print(f"Difficulté définie à: {difficulty}")
        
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

    def create_buttons(self, theme_colors=None):
        """Crée les boutons de l'interface avec les couleurs du thème actuel"""
        buttons = []
        y_pos = 375
        button_configs = [
            ("Toggle Moves", self.toggle_valid_moves),
            ("New Game", self.new_game),
            ("Change Theme", self.change_theme),
            ("Quit", sys.exit)
        ]
        
        # Utiliser les couleurs du thème spécifié ou du thème actuel
        if theme_colors is None:
            theme_colors = self.themes[self.current_theme]
            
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
    
    def update_button_colors(self, theme):
        """Met à jour les couleurs des boutons selon le thème actuel"""
        for button in self.buttons:
            button['color'] = theme['button_bg']
            button['text_color'] = theme['button_text']
            button['hover_color'] = theme['button_hover']
        
        # Recréer les boutons pour appliquer les nouvelles couleurs
        #self.buttons = self.create_buttons()
    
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
                
            pygame.draw.rect(self.screen, color, button['rect'], border_radius=5)
            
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
                    
        if self.show_valid_moves_enabled:
            valid_moves = self.game.board.get_valid_moves(self.game.now_playing.color)
            self.show_valid_moves(valid_moves)
        
        # Force une mise à jour de l'affichage avec le plateau actuel
        if hasattr(self, 'board') and hasattr(self, 'blacks') and hasattr(self, 'whites') and hasattr(self, 'current_player_color'):
            self.update(self.board, self.blacks, self.whites, self.current_player_color)
    
    def new_game(self):
        """Réinitialise le jeu"""
        self.game.restart()
        
    def load_theme_images(self):
        """Charge les images du thème actuel avec gestion d'erreur améliorée"""
        try:
            theme = self.themes[self.current_theme]
            print(f"Chargement du thème: {self.current_theme}")
            
            # Fonction pour charger une image avec gestion d'erreur
            def load_or_create_surface(filename, default_color, size=None):
                if size is None:
                    # Taille par défaut pour les pièces (légèrement plus petite que la case)
                    size = (self.SQUARE_SIZE - 8, self.SQUARE_SIZE - 8)
                
                try:
                    # Chemin complet de l'image
                    image_path = os.path.join('res', filename)
                    print(f"Tentative de chargement de l'image: {image_path}")
                    
                    # Vérifier si le fichier existe
                    if not os.path.exists(image_path):
                        print(f"Fichier non trouvé: {image_path}")
                        raise FileNotFoundError(f"Fichier non trouvé: {image_path}")
                    
                    # Charger et redimensionner l'image
                    image = pygame.image.load(image_path)
                    return pygame.transform.scale(image, size)
                    
                except (pygame.error, FileNotFoundError) as e:
                    print(f"Erreur lors du chargement de l'image {filename}: {e}")
                    print(f"Création d'une forme par défaut de couleur {default_color}")
                    
                    # Créer une surface par défaut
                    surface = pygame.Surface(size, pygame.SRCALPHA)
                    surface.fill((0, 0, 0, 0))  # Transparent
                    
                    # Dessiner un cercle de la couleur spécifiée
                    pygame.draw.ellipse(surface, default_color, 
                                     pygame.Rect(0, 0, size[0], size[1]))
                    
                    # Ajouter un contour pour les pièces blanches
                    if default_color == (255, 255, 255):
                        pygame.draw.ellipse(surface, (0, 0, 0), 
                                         pygame.Rect(0, 0, size[0], size[1]), 1)
                    
                    return surface

            # Charger les images des pièces
            self.black_img = load_or_create_surface(theme['black_piece'], (0, 0, 0))
            self.white_img = load_or_create_surface(theme['white_piece'], (255, 255, 255))
            
            # Indicateur de coup valide (plus petit)
            tip_size = (self.SQUARE_SIZE - 28, self.SQUARE_SIZE - 28)
            self.tip_img = load_or_create_surface(theme['tip'], (0, 255, 0, 180), tip_size)
            
            # Charger l'image du plateau
            try:
                board_path = os.path.join('res', theme['board'])
                print(f"Tentative de chargement du plateau: {board_path}")
                
                if os.path.exists(board_path):
                    self.board_img = pygame.transform.scale(
                        pygame.image.load(board_path),
                        (self.BOARD_SIZE, self.BOARD_SIZE)
                    )
                else:
                    raise FileNotFoundError(f"Image du plateau non trouvée: {board_path}")
                    
            except (pygame.error, FileNotFoundError) as e:
                print(f"Erreur lors du chargement du plateau: {e}")
                print("Création d'un plateau par défaut")
                
                # Créer un plateau par défaut
                self.board_img = pygame.Surface((self.BOARD_SIZE, self.BOARD_SIZE))
                self.board_img.fill((40, 120, 80))  # Vert foncé pour le plateau
                
                # Dessiner la grille
                for i in range(9):
                    # Lignes verticales
                    pygame.draw.line(self.board_img, (0, 0, 0), 
                                   (i * self.SQUARE_SIZE, 0),
                                   (i * self.SQUARE_SIZE, self.BOARD_SIZE), 2)
                    # Lignes horizontales
                    pygame.draw.line(self.board_img, (0, 0, 0),
                                   (0, i * self.SQUARE_SIZE),
                                   (self.BOARD_SIZE, i * self.SQUARE_SIZE), 2)
            
            # Image pour effacer une case
            self.clear_img = pygame.Surface((self.SQUARE_SIZE, self.SQUARE_SIZE))
            self.clear_img.fill(theme['background'])
            
            print(f"Chargement du thème {self.current_theme} terminé avec succès")
            
        except Exception as e:
            print(f"Erreur critique lors du chargement du thème: {e}")
            # Créer des images par défaut en cas d'erreur
            piece_size = (self.SQUARE_SIZE - 8, self.SQUARE_SIZE - 8)
            
            # Pièce noire
            self.black_img = pygame.Surface(piece_size, pygame.SRCALPHA)
            self.black_img.fill((0, 0, 0, 0))  # Transparent
            pygame.draw.ellipse(self.black_img, (0, 0, 0), 
                             pygame.Rect(0, 0, piece_size[0], piece_size[1]))
            
            # Pièce blanche
            self.white_img = pygame.Surface(piece_size, pygame.SRCALPHA)
            self.white_img.fill((0, 0, 0, 0))  # Transparent
            pygame.draw.ellipse(self.white_img, (255, 255, 255), 
                             pygame.Rect(0, 0, piece_size[0], piece_size[1]))
            pygame.draw.ellipse(self.white_img, (0, 0, 0), 
                             pygame.Rect(0, 0, piece_size[0], piece_size[1]), 1)
            
            # Indicateur de coup valide
            tip_size = (self.SQUARE_SIZE - 28, self.SQUARE_SIZE - 28)
            self.tip_img = pygame.Surface(tip_size, pygame.SRCALPHA)
            self.tip_img.fill((0, 0, 0, 0))  # Transparent
            pygame.draw.ellipse(self.tip_img, (0, 255, 0, 180), 
                             pygame.Rect(0, 0, tip_size[0], tip_size[1]))
            
            # Plateau par défaut
            self.board_img = pygame.Surface((self.BOARD_SIZE, self.BOARD_SIZE))
            self.board_img.fill((40, 120, 80))  # Vert foncé
            for i in range(9):
                pygame.draw.line(self.board_img, (0, 0, 0), 
                               (i * self.SQUARE_SIZE, 0),
                               (i * self.SQUARE_SIZE, self.BOARD_SIZE), 2)
                pygame.draw.line(self.board_img, (0, 0, 0),
                               (0, i * self.SQUARE_SIZE),
                               (self.BOARD_SIZE, i * self.SQUARE_SIZE), 2)
            
            # Image pour effacer une case
            self.clear_img = pygame.Surface((self.SQUARE_SIZE, self.SQUARE_SIZE))
            self.clear_img.fill(self.BACKGROUND)

    def change_theme(self):
        """Change le thème du jeu et met à jour complètement l'interface"""
        # Sauvegarder l'état actuel du plateau
        board_copy = [row[:] for row in self.board] if hasattr(self, 'board') else None
        
        # Changer de thème
        themes = list(self.themes.keys())
        current_index = themes.index(self.current_theme)
        next_index = (current_index + 1) % len(themes)
        self.current_theme = themes[next_index]
        
        # Mettre à jour les couleurs de fond et les images
        theme = self.themes[self.current_theme]
        self.BACKGROUND = theme['background']
        
        # Recharger les images du thème
        self.load_theme_images()
        
        # Mettre à jour les couleurs des boutons
        self.update_button_colors(theme)
        
        self.draw_buttons()

        # Recréer complètement le fond
        self.background = pygame.Surface(self.screen.get_size()).convert()
        self.background.fill(self.BACKGROUND)
        self.score1 = pygame.Surface((self.score_size, self.score_size))
        self.score2 = pygame.Surface((self.score_size, self.score_size))
        self.screen.blit(self.background, (0, 0))
        
        # Redessiner le plateau
        self.screen.blit(self.board_img, self.BOARD_POS)
        
        # Redessiner les boutons
        self.draw_buttons()
        
        # Redessiner toutes les pièces
        if board_copy:
            for i in range(8):
                for j in range(8):
                    if board_copy[i][j] != 0:
                        self.put_stone((i, j), board_copy[i][j])
        
        # Réafficher les coups valides si activé
        if self.show_valid_moves_enabled and self.game:
            valid_moves = self.game.board.get_valid_moves(self.game.now_playing.color)
            self.show_valid_moves(valid_moves)
        
        # Mettre à jour les scores si disponibles
        if hasattr(self, 'blacks') and hasattr(self, 'whites') and hasattr(self, 'current_player_color'):
            blacks_str = '%02d ' % int(self.blacks)
            whites_str = '%02d ' % int(self.whites)
            self.showScore(blacks_str, whites_str, self.current_player_color)
            self.draw_score_progress_bar(self.blacks, self.whites)
        
        # Mettre à jour tout l'écran
        pygame.display.flip()
        
        print(f"Thème changé pour: {self.current_theme}")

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
        self.screen.blit(self.board_img, self.BOARD_POS, self.board_img.get_rect())
        
        # Draw buttons
        self.draw_buttons()
        
        # Initialize board state if not already done
        if not hasattr(self, 'board'):
            self.board = [[EMPTY for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]
            # Set initial pieces
            self.board[3][3] = WHITE
            self.board[4][4] = WHITE
            self.board[3][4] = BLACK
            self.board[4][3] = BLACK
        
        # Display initial pieces
        self.put_stone((3, 3), WHITE)
        self.put_stone((4, 4), WHITE)
        self.put_stone((3, 4), BLACK)
        self.put_stone((4, 3), BLACK)
        
        if self.show_valid_moves_enabled and self.game:
            valid_moves = self.game.board.get_valid_moves(BLACK)  # Black starts
            self.show_valid_moves(valid_moves)

        pygame.display.flip()

    def put_stone(self, pos, color):
        """ draws piece with given position and color """
        if pos is None:
            return

        # flip orientation (because xy screen orientation)
        pos = (pos[1], pos[0])

        # Sélectionner l'image appropriée
        if color == BLACK:
            img = self.black_img
        elif color == WHITE:
            img = self.white_img
        else:
            img = self.tip_img

        # Calculer la position du carré
        square_x = pos[0] * self.SQUARE_SIZE + self.BOARD_POS[0]
        square_y = pos[1] * self.SQUARE_SIZE + self.BOARD_POS[1]
        
        """# Redessiner le fond de la case
        pygame.draw.rect(self.screen, (40, 120, 80),  # Même vert que le plateau
                        (square_x, square_y, self.SQUARE_SIZE, self.SQUARE_SIZE))
        
        # Redessiner les bordures de la case
        pygame.draw.rect(self.screen, (0, 0, 0),
                        (square_x, square_y, self.SQUARE_SIZE, self.SQUARE_SIZE), 2)
        
        # Dessiner la pièce pour qu'elle remplisse exactement la case (avec une petite marge)
        margin = 4  # Marge de 4 pixels sur chaque côté
        piece_rect = pygame.Rect(
            square_x + margin, 
            square_y + margin, 
            self.SQUARE_SIZE - 2*margin, 
            self.SQUARE_SIZE - 2*margin
        )
        
        if color == BLACK:
            pygame.draw.ellipse(self.screen, (0, 0, 0), piece_rect)
        elif color == WHITE:
            pygame.draw.ellipse(self.screen, (255, 255, 255), piece_rect)
            pygame.draw.ellipse(self.screen, (0, 0, 0), piece_rect, 1)  # Contour noir
        else:  # Indicateur de coup valide
            # Dessiner un petit cercle vert semi-transparent
            pygame.draw.ellipse(self.screen, (0, 255, 0, 128), piece_rect.inflate(-20, -20))
        
        # Mettre à jour uniquement la zone modifiée
        pygame.display.update(pygame.Rect(square_x, square_y, self.SQUARE_SIZE, self.SQUARE_SIZE))"""

        offset_x=(self.SQUARE_SIZE - img.get_width())//2
        offset_y=(self.SQUARE_SIZE - img.get_height())//2
        
        x=square_x-offset_x
        y=square_y-offset_y

        self.screen.blit(img, (x, y), img.get_rect())
        pygame.display.flip()


    def clear_square(self, pos):
        """Efface une case du plateau et redessine le fond"""
        # flip orientation
        pos = (pos[1], pos[0])

        # Calculer la position du carré
        square_x = pos[0] * self.SQUARE_SIZE + self.BOARD_POS[0]
        square_y = pos[1] * self.SQUARE_SIZE + self.BOARD_POS[1]
        
        """# Redessiner le fond de la case (vert)
        pygame.draw.rect(self.screen, (40, 120, 80),  # Vert du plateau
                        (square_x, square_y, self.SQUARE_SIZE, self.SQUARE_SIZE))
        
        # Redessiner les bordures de la case
        pygame.draw.rect(self.screen, (0, 0, 0),
                        (square_x, square_y, self.SQUARE_SIZE, self.SQUARE_SIZE), 2)
        
        # Mettre à jour uniquement la zone modifiée
        pygame.display.update(pygame.Rect(square_x, square_y, self.SQUARE_SIZE, self.SQUARE_SIZE))"""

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
        while True:
            # Mettre à jour les animations en cours
            if self.active_animations:
                has_active = self.update_animations()
                if has_active:
                    continue
                    
            for event in pygame.event.get():
                if event.type == MOUSEBUTTONDOWN:
                    (mouse_x, mouse_y) = pygame.mouse.get_pos()
                    
                    # Vérifie si un bouton a été cliqué
                    if self.handle_button_click((mouse_x, mouse_y)):
                        continue

                    # Vérifier si le clic est dans les limites du plateau
                    if mouse_x < self.BOARD_POS[0] or \
                       mouse_x > self.BOARD_POS[0] + self.BOARD_SIZE or \
                       mouse_y < self.BOARD_POS[1] or \
                       mouse_y > self.BOARD_POS[1] + self.BOARD_SIZE:
                        continue

                    # Calculer la position sur le plateau
                    board_x = int((mouse_x - self.BOARD_POS[0]) // self.SQUARE_SIZE)
                    board_y = int((mouse_y - self.BOARD_POS[1]) // self.SQUARE_SIZE)
                    
                    # Vérifier si les coordonnées sont valides
                    if 0 <= board_x < 8 and 0 <= board_y < 8:
                        # Inverser les coordonnées pour la logique du jeu
                        position = (board_y, board_x)
                        # Vérifier si le coup est valide
                        if self.game and position in self.game.board.get_valid_moves(self.game.now_playing.color):
                            return position

                elif event.type == QUIT:
                    sys.exit(0)

            # Mise à jour continue des boutons (pour l'effet de survol)
            self.screen.blit(self.background, (self.BUTTON_X, 0), 
                           pygame.Rect(self.BUTTON_X, 0, 
                                     self.SCREEN_SIZE[0] - self.BUTTON_X, 
                                     self.SCREEN_SIZE[1]))
            self.draw_buttons()
            pygame.display.update(pygame.Rect(self.BUTTON_X, 0, 
                                            self.SCREEN_SIZE[0] - self.BUTTON_X, 
                                            self.SCREEN_SIZE[1]))

            pygame.time.wait(50)  # Réduire l'utilisation du CPU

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

    def update(self, board, blacks_score, whites_score, current_player):
        """
        Update the game display
        Args:
            board: Current game board state
            blacks_score: Score for black player
            whites_score: Score for white player
            current_player: Current player's color
        """
        # Sauvegarder l'ancien état du plateau si disponible
        old_board = None
        if hasattr(self, 'board'):
            old_board = [row[:] for row in self.board]

        # Sauvegarder les références pour les autres méthodes
        self.board = board
        self.blacks = blacks_score
        self.whites = whites_score
        self.current_player_color = current_player
        
        # Redessiner complètement le fond et le plateau
        self.screen.fill(self.BACKGROUND)
        self.screen.blit(self.board_img, self.BOARD_POS)
        
        # Mettre à jour l'affichage du plateau
        if old_board:
            for i in range(8):
                for j in range(8):
                    # Si la case a changé et n'est pas vide dans le nouvel état
                    if old_board[i][j] != board[i][j] and board[i][j] != 0:
                        # Si la case était vide avant, juste placer la pièce sans animation
                        if old_board[i][j] == 0:
                            self.put_stone((i, j), board[i][j])
                        else:
                            # Sinon lancer une animation de retournement
                            self.flip_piece((i, j), old_board[i][j], board[i][j])
        else:
            # Premier affichage, on place toutes les pièces sans animation
            for i in range(8):
                for j in range(8):
                    if board[i][j] != 0:
                        self.put_stone((i, j), board[i][j])

        
        # Afficher les coups valides si activé, si bug regarder ici par rapport a fonction initial
        if self.show_valid_moves_enabled and self.game: 
            valid_moves = self.game.board.get_valid_moves(current_player)
            self.show_valid_moves(valid_moves)

        # Mise à jour des scores
        blacks_str = '%02d ' % int(blacks_score)
        whites_str = '%02d ' % int(whites_score)
        self.showScore(blacks_str, whites_str, current_player)
        self.draw_score_progress_bar(blacks_score, whites_score)
        
        # Dessiner les boutons
        self.draw_buttons()
        
        # Mettre à jour tout l'écran
        pygame.display.flip()

    def showScore(self, blackStr, whiteStr, current_player_color):
        """Affiche les scores des joueurs avec les couleurs du thème actuel"""
        # Couleurs pour les cercles de score
        black_background = self.BLACK
        white_background = self.WHITE
        
        # Position des cercles de score
        black_circle_center = (int(self.BLACK_LAB_POS[0])+40, int(self.BLACK_LAB_POS[1])+40)
        white_circle_center = (int(self.WHITE_LAB_POS[0])+40, int(self.WHITE_LAB_POS[1])+40)
        
        # Rayon du cercle
        circle_radius = 40
        
        # Effacer la zone des scores avant de redessiner
        # Zone du score noir
        pygame.draw.rect(self.screen, self.BACKGROUND, 
                       (self.BLACK_LAB_POS[0], self.BLACK_LAB_POS[1], 
                        circle_radius*2, circle_radius*2))
        
        # Zone du score blanc
        pygame.draw.rect(self.screen, self.BACKGROUND, 
                       (self.WHITE_LAB_POS[0], self.WHITE_LAB_POS[1], 
                        circle_radius*2, circle_radius*2))
        
        # Dessiner les cercles de fond
        pygame.draw.circle(self.screen, black_background, black_circle_center, circle_radius)
        pygame.draw.circle(self.screen, white_background, white_circle_center, circle_radius)
        
        # Dessiner le texte des scores
        text = self.scoreFont.render(blackStr, True, self.WHITE)
        text2 = self.scoreFont.render(whiteStr, True, self.BLACK)
        
        # Positionner le texte au centre des cercles
        black_text_rect = text.get_rect(center=black_circle_center)
        white_text_rect = text2.get_rect(center=white_circle_center)
        
        # Afficher le texte
        self.screen.blit(text, black_text_rect)
        self.screen.blit(text2, white_text_rect)
        
        # Mettre à jour uniquement les zones des scores
        pygame.display.update(pygame.Rect(self.BLACK_LAB_POS[0], self.BLACK_LAB_POS[1], 
                                        circle_radius*2, circle_radius*2))
        pygame.display.update(pygame.Rect(self.WHITE_LAB_POS[0], self.WHITE_LAB_POS[1], 
                                        circle_radius*2, circle_radius*2))

        #possibilite de faire avec un cercle plutot

    def wait_quit(self):
        # wait user to close window
        for event in pygame.event.get():
            if event.type == QUIT:
                sys.exit(0)
            elif event.type == KEYDOWN:
                break
                         



    def draw_board(self):
        # Draw the base board
        self.screen.blit(self.board_img, self.BOARD_POS)
        
        # Calculate cell size for proper centering
        cell_width = self.SQUARE_SIZE
        cell_height = self.SQUARE_SIZE
        
        # Draw pieces
        for i in range(8):
            for j in range(8):
                x = self.BOARD_POS[0] + j * cell_width
                y = self.BOARD_POS[1] + i * cell_height
                
                if self.board[i][j] == BLACK:
                    self.screen.blit(self.black_img, (x, y))
                elif self.board[i][j] == WHITE:
                    self.screen.blit(self.white_img, (x, y))
                elif self.show_hints and (i, j) in self.valid_moves:
                    self.screen.blit(self.tip_img, (x, y))

    def handle_click(self, pos):
        # Convert screen coordinates to board coordinates
        x, y = pos
        
        # Check if click is within board boundaries
        board_rect = pygame.Rect(self.BOARD_POS[0], self.BOARD_POS[1], 
                            self.BOARD_SIZE, self.BOARD_SIZE)
        
        if not board_rect.collidepoint(x, y):
            return None
        
        # Convert to board coordinates
        board_x = (x - self.BOARD_POS[0]) // self.SQUARE_SIZE
        board_y = (y - self.BOARD_POS[1]) // self.SQUARE_SIZE
        
        return (board_y, board_x)  # Flip coordinates to match your game logic

    def set_valid_moves(self, moves):
        """Set the current valid moves for highlighting"""
        self.valid_moves = moves

    def toggle_hints(self):
        """Toggle the display of move hints"""
        self.show_hints = not self.show_hints

    def get_square_rect(self, pos):
        """Retourne le rectangle correspondant à une case du plateau"""
        # flip orientation (because xy screen orientation)
        pos = (pos[1], pos[0])
        
        x = pos[0] * self.SQUARE_SIZE + self.BOARD_POS[0]
        y = pos[1] * self.SQUARE_SIZE + self.BOARD_POS[1]
        
        return pygame.Rect(x, y, self.SQUARE_SIZE, self.SQUARE_SIZE)

    def show_message(self, message, duration=1.5):
        """Affiche un message temporaire à l'écran"""
        # Créer une surface semi-transparente
        overlay = pygame.Surface((self.SCREEN_SIZE[0], 100), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))  # Fond noir semi-transparent
        
        # Créer le texte
        font = pygame.font.SysFont("Arial", 24)
        text = font.render(message, True, (255, 255, 255))
        text_rect = text.get_rect(center=(self.SCREEN_SIZE[0]//2, 50))
        
        # Afficher le message
        self.screen.blit(overlay, (0, self.SCREEN_SIZE[1]//2 - 50))
        self.screen.blit(text, text_rect.move(0, self.SCREEN_SIZE[1]//2 - 50))
        pygame.display.flip()
        
        # Attendre la durée spécifiée
        pygame.time.wait(int(duration * 1000))



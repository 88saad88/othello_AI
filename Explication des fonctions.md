# Documentation du Projet Othello

## Structure Globale du Projet

```
projet_final/
├── main.py                # Point d'entrée du programme
├── board.py               # Logique du plateau et règles du jeu
├── player.py              # Classes des différents types de joueurs
├── config.py              # Configuration et constantes
├── audio.py               # Reconnaissance vocale (optionnel)
├── Flipanimation.py       # Animation de retournement des pièces
├── ui/
│   ├── __init__.py        # Initialisation du package UI
│   ├── gui_pygame.py      # Interface graphique avec Pygame
│   └── Flipanimation.py   # Animation de retournement (copie)
├── ai/
│   └── neural/
│       ├── model.py       # Modèle d'IA neuronale
│       └── othello_model.h5 # Modèle pré-entraîné
├── res/                   # Ressources graphiques
│   ├── board.bmp          # Image du plateau
│   ├── preta.bmp          # Image des pièces noires
│   ├── branca.bmp         # Image des pièces blanches
│   └── ...                # Autres ressources
├── requirements.txt       # Dépendances du projet
└── README.md              # Documentation utilisateur
```

## Description des Modules Principaux

### 1. `main.py`

Point d'entrée du programme qui initialise le jeu et gère la boucle principale.

**Fonctions principales :**
- `main()` : Fonction principale qui démarre le jeu
- `Game.__init__()` : Initialise le jeu
- `Game.start()` : Démarre l'interface du jeu
- `Game.initialize_game()` : Configure les joueurs et commence la partie
- `Game.run_game_loop()` : Boucle principale du jeu
- `Game.create_player()` : Crée un joueur selon le type spécifié
- `Game.switch_player()` : Change le joueur actuel
- `Game.restart()` : Réinitialise le jeu

### 2. `board.py`

Contient la logique du plateau et les règles du jeu Othello.

**Fonctions principales :**
- `Board.__init__()` : Initialise un nouveau plateau de jeu
- `Board.copy()` : Crée une copie profonde du plateau
- `Board.get_valid_moves()` : Retourne les coups valides pour une couleur
- `Board.lookup()` : Recherche les coups valides dans les 8 directions
- `Board.check_direction()` : Vérifie une direction spécifique pour un coup valide
- `Board.apply_move()` : Applique un coup et retourne les pions capturés
- `Board.flip()` : Capture les pions adverses dans une direction
- `Board.count_stones()` : Compte le nombre de pions de chaque couleur
- `Board.game_ended()` : Vérifie si la partie est terminée
- `Board.get_winner()` : Retourne le gagnant de la partie

### 3. `player.py`

Définit les différents types de joueurs (humain, IA, aléatoire).

**Classes et méthodes principales :**
- `Player` : Classe de base pour tous les joueurs
  - `get_current_board()` : Met à jour le plateau actuel
  - `get_move()` : Méthode abstraite à implémenter par les sous-classes
- `Human` : Joueur humain contrôlé par l'interface utilisateur
- `RandomPlayer` : Joueur qui choisit un coup aléatoire
- `Computer` : Joueur IA basé sur l'algorithme Minimax
  - `evaluate_board()` : Évalue la position du plateau
- `NeuralNetworkPlayer` : Joueur IA basé sur un réseau de neurones
  - `load_model()` : Charge le modèle CNN préentraîné
  - `prepare_input()` : Prépare l'entrée pour le modèle CNN

### 4. `config.py`

Contient les constantes et la configuration globale du jeu.

**Constantes principales :**
- Couleurs des joueurs (`BLACK`, `WHITE`, `EMPTY`)
- Types de joueurs (`HUMAN`, `COMPUTER`, `RANDOM`, `NEURAL`)
- Niveaux de difficulté (`EASY`, `MEDIUM`, `HARD`)
- Configuration du plateau (`BOARD_SIZE`, `INITIAL_STONES`)
- Thèmes de l'interface (`THEMES`)

### 5. `ui/gui_pygame.py`

Interface graphique du jeu utilisant Pygame.

**Fonctions principales :**
- `Gui.__init__()` : Initialise l'interface graphique
- `Gui.show_menu()` : Affiche le menu principal
- `Gui.show_game()` : Affiche l'écran de jeu
- `Gui.update()` : Met à jour l'affichage du jeu
- `Gui.put_stone()` : Dessine une pièce à une position donnée
- `Gui.get_mouse_input()` : Récupère l'entrée de la souris
- `Gui.show_valid_moves()` : Affiche les coups valides
- `Gui.load_theme_images()` : Charge les images du thème actuel
- `Gui.change_theme()` : Change le thème visuel
- `Gui.show_winner()` : Affiche l'écran de fin de partie
- `Gui.draw_buttons()` : Dessine les boutons de l'interface
- `Gui.handle_button_click()` : Gère les clics sur les boutons
- `Gui.toggle_valid_moves()` : Active/désactive l'affichage des coups valides
- `Gui.show_message()` : Affiche un message temporaire

### 6. `Flipanimation.py`

Gère l'animation de retournement des pièces.

**Fonctions principales :**
- `FlipAnimation.__init__()` : Initialise une animation
- `FlipAnimation.update()` : Met à jour l'état de l'animation
- `FlipAnimation.draw()` : Dessine l'animation de retournement

### 7. `audio.py`

Module optionnel pour la reconnaissance vocale.

**Fonctions principales :**
- `transcrire_parole()` : Capture la parole et la transcrit en texte
- `obtenir_coordonnees()` : Obtient les coordonnées de jeu à partir de la commande vocale

### 8. `ai/neural/model.py`

Modèle d'IA neuronale pour le jeu Othello.

**Fonctions principales :**
- `OthelloAI.__init__()` : Initialise l'IA
- `OthelloAI._build_network()` : Construit l'architecture du réseau neuronal
- `OthelloAI.predict()` : Fait une prédiction pour un état de plateau donné
- `OthelloAI.train()` : Entraîne le modèle
- `OthelloAI.save()` : Sauvegarde le modèle
- `OthelloAI.load()` : Charge le modèle

## Flux d'Exécution

1. `main.py` crée une instance de `Game`
2. `Game.start()` affiche le menu principal via `Gui.show_menu()`
3. L'utilisateur sélectionne les options de jeu
4. `Game.initialize_game()` configure les joueurs et le plateau
5. `Game.run_game_loop()` démarre la boucle principale :
   - Récupère les coups valides
   - Met à jour l'affichage
   - Fait jouer le joueur actuel
   - Applique le coup et retourne les pions
   - Passe au joueur suivant
6. La partie se termine quand aucun joueur ne peut jouer
7. `Gui.show_winner()` affiche le résultat

## Modes de Jeu

1. **Humain vs Humain** : Deux joueurs humains s'affrontent
2. **Humain vs Ordinateur** : Un joueur humain contre l'IA
   - Facile : L'IA joue des coups aléatoires
   - Moyen : L'IA utilise une stratégie simple
   - Difficile : L'IA utilise l'algorithme Minimax ou le réseau neuronal
3. **Ordinateur vs Ordinateur** : Deux IA s'affrontent

## Fonctionnalités de l'Interface

- **Affichage des coups valides** : Indique les cases où le joueur peut jouer
- **Changement de thème** : Permet de changer l'apparence du jeu
- **Animation de retournement** : Anime le retournement des pièces capturées
- **Barre de progression du score** : Affiche visuellement le rapport de forces
- **Messages d'information** : Indique les événements importants (tour passé, fin de partie)

## Algorithmes Clés

### Recherche des Coups Valides
1. Pour chaque pièce du joueur actuel sur le plateau
2. Vérifier les 8 directions (N, NE, E, SE, S, SO, O, NO)
3. Si on trouve une séquence de pièces adverses suivie d'une pièce du joueur actuel
4. La case vide au début de cette séquence est un coup valide

### Application d'un Coup
1. Placer une pièce à la position choisie
2. Pour chaque direction, vérifier s'il y a des pièces à capturer
3. Retourner toutes les pièces adverses encadrées

### IA Minimax (Computer)
1. Évaluer la position actuelle
2. Générer tous les coups possibles
3. Pour chaque coup, simuler le plateau résultant
4. Choisir le coup qui maximise le score du joueur

### IA Neuronale (NeuralNetworkPlayer)
1. Convertir l'état du plateau en format approprié pour le CNN
2. Utiliser le modèle pour prédire les scores de chaque position
3. Filtrer pour ne garder que les coups valides
4. Choisir le coup avec le score le plus élevé
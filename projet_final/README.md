# Othello Game

Un jeu d'Othello (Reversi) implémenté en Python avec une interface graphique Pygame, des animations fluides et plusieurs modes de jeu.

## 🎮 Fonctionnalités

- Interface graphique moderne avec Pygame
- Plusieurs modes de jeu :
  - Joueur vs Joueur
  - Joueur vs IA
  - IA vs IA
- 3 niveaux de difficulté pour l'IA
- Animations de retournement des pions
- 3 thèmes visuels différents
- Affichage des coups valides
- Barre de progression du score
- Reconnaissance vocale pour les commandes (optionnel)

## 🛠️ Installation

1. Clonez le dépôt :

bash
git clone https://github.com/votre-username/othello-game.git
cd othello-game

2. Créez un environnement virtuel (recommandé) :

bash
python -m venv venv

- Windows
venv\Scripts\activate
- Unix/MacOS
source venv/bin/activate

3. Installez les dépendances :

bash
pip install -r requirements.txt


## 🚀 Lancement du jeu

bash
python main.py



## 📖 Comment jouer

### Menu Principal
- Choisissez la difficulté (Facile, Moyen, Difficile)
- Sélectionnez le type de joueur pour les pions noirs et blancs
- Cliquez sur "Play" pour commencer

### Pendant le jeu
- **Jouer un coup** : Cliquez sur une case valide
- **Voir les coups valides** : Utilisez le bouton "Toggle Moves"
- **Nouvelle partie** : Cliquez sur "New Game"
- **Changer de thème** : Utilisez le bouton "Change Theme"
- **Quitter** : Cliquez sur "Quit" ou fermez la fenêtre

### Commandes vocales (optionnel)
- Dites "play" suivi des coordonnées (ex: "play A1")
- Les coordonnées vont de A1 à H8

## 🎯 Règles du jeu

1. Les noirs commencent toujours
2. Un coup valide doit encadrer des pions adverses
3. Les pions encadrés sont retournés
4. Si un joueur ne peut pas jouer, son tour est passé
5. La partie se termine quand :
   - Le plateau est plein
   - Aucun joueur ne peut jouer
   - Un joueur n'a plus de pions

## 🎨 Thèmes disponibles

- **Default** : Thème classique bleu
- **Dark** : Thème sombre
- **Wood** : Thème bois naturel

## 📁 Structure du projet


projet_final/
├── main.py               # Point d'entrée du jeu
├── board.py              # Contient la logique du plateau de jeu
├── player.py             # Définit les classes et comportements des joueurs
├── config.py             # Paramètres de configuration du jeu (constantes, options)
├── audio.py              # Module de reconnaissance vocale
├── flipanimation.py      # Gestion des animations de retournement
│
├── ui/                   # Dossier pour l'interface utilisateur
│   ├── __init__.py       # Rend le dossier ui importable comme module
│   └── gui_pygame.py     # Interface graphique avec Pygame
│
└── res/                  # Ressources graphiques (images, sons, etc.)
    └── ...               # Exemple : images/, sons/, polices/




## 🔧 Configuration requise

- Python 3.7+
- Pygame 2.0.0+
- Pygame-menu 4.2.0+
- Autres dépendances listées dans requirements.txt

## 🤝 Contribution

Les contributions sont les bienvenues ! N'hésitez pas à :
1. Fork le projet
2. Créer une branche (`git checkout -b feature/AmazingFeature`)
3. Commit vos changements (`git commit -m 'Add some AmazingFeature'`)
4. Push sur la branche (`git push origin feature/AmazingFeature`)
5. Ouvrir une Pull Request

## 📝 Licence

Ce projet est sous licence MIT. Voir le fichier `LICENSE` pour plus de détails.

## 👥 Auteurs

- Votre nom
- Autres contributeurs

## 🙏 Remerciements

- Humberto Henrique Campos Pinheiro pour l'inspiration du code original
- La communauté Pygame pour leurs ressources et support

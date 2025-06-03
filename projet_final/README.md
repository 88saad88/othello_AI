# Othello Game

Un jeu d'Othello (Reversi) moderne avec interface web, multijoueur en ligne et IA avancée.

## 🎮 Fonctionnalités

- Interface web moderne et responsive
- Plusieurs modes de jeu :
  - Solo vs IA (3 niveaux de difficulté)
  - Multijoueur local
  - Multijoueur en ligne
  - IA vs IA (en solo et en ligne)
- Animations fluides et effets sonores
- 3 thèmes visuels (clair, sombre, personnalisé)
- Système d'indices intelligent
- Annulation de coups
- Affichage des coups valides
- Scores en temps réel

## 🛠️ Installation

1. Clonez le dépôt :
```bash
git clone https://github.com/votre-username/othello-game.git
cd othello-game
```

2. Créez un environnement virtuel (recommandé) :
```bash
python -m venv venv

# Windows
venv\Scripts\activate
# Unix/MacOS
source venv/bin/activate
```

3. Installez les dépendances :
```bash
pip install -r requirements.txt
```

## 🚀 Lancement du jeu

### Mode Serveur
```bash
python app.py --mode server --port 4321
```

### Mode Client
```bash
python app.py --mode client --ip <IP_DU_SERVEUR> --port 4321
```

### Mode IA vs IA
```bash
# Sur le serveur
python app.py --mode server --port 4321 --ai-vs-ai

# Sur le client
python app.py --mode client --ip <IP_DU_SERVEUR> --port 4321 --ai-vs-ai
```

## 📖 Comment jouer

### Menu Principal
- Choisissez le mode de jeu (Solo, En ligne)
- En mode solo, sélectionnez la difficulté de l'IA
- En mode en ligne, choisissez d'être serveur (Noir) ou client (Blanc)

### Pendant le jeu
- **Jouer un coup** : Cliquez sur une case valide
- **Voir les coups valides** : Utilisez le bouton "Hint"
- **Nouvelle partie** : Cliquez sur "Restart"
- **Annuler un coup** : Utilisez le bouton "Undo"
- **Changer de thème** : Utilisez le bouton "Theme"
- **Son** : Activez/désactivez avec le bouton "Sound"

### Mode en ligne
- Le serveur (Noir) commence toujours
- Le client (Blanc) doit initier la partie
- Les coups sont synchronisés en temps réel
- Gestion automatique des déconnexions

## 🎯 Règles du jeu

1. Les noirs commencent toujours
2. Un coup valide doit encadrer des pions adverses
3. Les pions encadrés sont retournés
4. Si un joueur ne peut pas jouer, son tour est passé
5. La partie se termine quand :
   - Le plateau est plein
   - Aucun joueur ne peut jouer
   - Un joueur n'a plus de pions

## 🔧 Configuration requise

- Python 3.7+
- Flask
- Flask-SocketIO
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

- La communauté Flask pour leurs ressources et support
- Les contributeurs open source pour leurs bibliothèques

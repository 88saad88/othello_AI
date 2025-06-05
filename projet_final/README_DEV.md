# Othello Project - Guide Développeur

## 📁 Structure du Projet

```
projet_final/
├── app.py                  # Application Flask principale
├── src/                    # Code source Python
│   ├── __init__.py        
│   ├── othello_engine.py   # Moteur de jeu Othello
│   └── audio.py           # Gestion audio
├── tests/                  # Tests
│   ├── __init__.py
│   ├── test_othello_engine.py
│   └── test_client_c.c    # Client C de test
├── templates/              # Templates HTML
├── static/                 # Assets statiques (CSS, JS, images)
├── requirements.txt        # Dépendances Python
├── Dockerfile             # Configuration Docker
├── docker-compose.yml     # Orchestration Docker
└── README_DEV.md          # Ce fichier
```

## 🚀 Installation et Développement

### Installation locale

```bash
# Créer un environnement virtuel
python -m venv venv
source venv/bin/activate  # Sur Windows: venv\Scripts\activate

# Installer les dépendances
pip install -r requirements.txt

# Lancer l'application
python app.py
```

### Avec Docker

```bash
# Lancer en mode production
docker-compose up othello-app

# Lancer en mode développement (rechargement automatique)
docker-compose --profile dev up othello-dev

# Construire l'image
docker build -t othello-game .
```

## 🧪 Tests

```bash
# Lancer tous les tests
pytest tests/ -v

# Lancer un test spécifique
pytest tests/test_othello_engine.py -v

# Lancer avec couverture
pytest tests/ --cov=src --cov-report=html
```

## 📝 Architecture

### Backend (Python)
- **app.py** : Serveur Flask principal avec WebSocket
- **src/othello_engine.py** : Logique de jeu, IA, gestion du plateau
- **src/audio.py** : Gestion des fonctionnalités audio (TTS, reconnaissance vocale)

### Frontend (JavaScript)
- **static/js/game.js** : Logique de jeu côté client
- **static/js/network.js** : Gestion des communications réseau
- **static/js/ai.js** : IA avancée côté client

### Protocole Réseau
Le jeu utilise un protocole TCP avec format pipe-separated :
- `0` : Initialiser la partie
- `1|MOVE|PLAYER` : Jouer un coup
- `2|WINNER` : Fin de partie
- `-1|ROLE` : Attribution de rôle

## 🔧 Développement

### Ajouter une nouvelle fonctionnalité

1. **Backend** : Ajouter la logique dans `src/`
2. **Frontend** : Modifier `static/js/`
3. **Tests** : Ajouter des tests dans `tests/`
4. **Documentation** : Mettre à jour les README

### Structure des imports

```python
# Imports depuis src/
from src.othello_engine import GameManager, Player
from src.audio import AudioManager
```

### Conventions de code

- **Python** : Suivre PEP 8, utiliser Black pour le formatage
- **JavaScript** : Utiliser ES6+, documenter les fonctions importantes
- **CSS** : Organisation modulaire, variables CSS pour les thèmes

## 🌐 Déploiement

### Production avec Docker

```bash
# Construire et lancer
docker-compose up --build

# En mode détaché
docker-compose up -d
```

### Variables d'environnement

```bash
FLASK_ENV=production      # Mode de Flask
FLASK_DEBUG=0             # Debug désactivé en production
PORT=4322                 # Port d'écoute
```

## 📊 Monitoring

L'application expose des endpoints pour le monitoring :
- `GET /` : Interface principale
- `GET /api/get-server-ip` : IP du serveur
- WebSocket sur `/socket.io` : Communications temps réel

## 🤝 Contribution

1. Fork le projet
2. Créer une branche feature (`git checkout -b feature/nouvelle-fonctionnalite`)
3. Commit les changements (`git commit -am 'Ajout nouvelle fonctionnalité'`)
4. Push la branche (`git push origin feature/nouvelle-fonctionnalite`)
5. Créer une Pull Request 
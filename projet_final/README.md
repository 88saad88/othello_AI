# 🎮 Othello Game

Un jeu d'Othello (Reversi) moderne avec interface web, multijoueur en ligne et IA avancée.

## ✨ Fonctionnalités

- 🌐 **Interface web moderne** et responsive
- 🤖 **3 niveaux d'IA** (Easy, Medium, Hard avec implémentation C)
- 🎮 **Multiples modes de jeu** :
  - Solo vs IA
  - Multijoueur local  
  - Multijoueur en ligne (TCP/WebSocket)
  - IA vs IA
- 🎨 **Interface élégante** avec animations fluides
- 🔊 **Effets sonores** et thèmes visuels
- 💡 **Système d'indices** et coups valides
- ↩️ **Annulation de coups**
- 📊 **Scores temps réel**

## 🚀 Installation & Lancement

### Installation rapide
```bash
git clone <votre-repo>
cd projet_final

# Environnement virtuel (recommandé)
python -m venv venv
# Windows: venv\Scripts\activate
# Linux/Mac: source venv/bin/activate

# Dépendances
pip install -r requirements.txt
```

### Lancement du jeu
```bash
# Serveur de jeu
python app.py

# Interface web: http://localhost:4322
```

## 🎯 Utilisation

### Interface Web
1. **Ouvrir** `http://localhost:4322`
2. **Choisir le mode** :
   - **Local** : Jeu sur la même machine
   - **Online** : Multijoueur réseau
   - **AI vs AI** : Observer les IA s'affronter
3. **Jouer** : Cliquer sur les cases vertes valides

### Multijoueur Réseau
1. **Serveur** : Cliquer "Host Game" → Noter l'IP affichée
2. **Client** : Cliquer "Join Game" → Saisir l'IP du serveur
3. **Communication automatique** via TCP/WebSocket

## 🔧 Architecture Technique

### 📡 **Protocole de Communication**
- **Port TCP** : 4321 (communication inter-programmes)
- **Port Web** : 4322 (interface utilisateur)
- **Format messages** : `{code}|{arg1}|{arg2}` (TCP) ou JSON (WebSocket)

### 🌉 **Architecture Bridge**
```
Client Web (JS) → WebSocket → Bridge → TCP → Serveur Core
Client TCP (C/Python) → TCP direct → Serveur Core
```

### 🧠 **IA Avancée**
- **Easy** : Coups aléatoires
- **Medium** : Évaluation stratégique, minimax
- **Hard** : Extension C optimisée, recherche profonde
  - Tables de transposition
  - Pattern recognition  
  - Recherche exhaustive en endgame

## 📋 **Codes de Communication TCP**

| Code | Fonction | Format | Exemple |
|------|----------|--------|---------|
| **0** | Initialiser partie | `0` | `0` |
| **1** | Jouer coup | `1\|A3\|B` | `1\|D3\|B` |
| **2** | Fin de partie | `2\|B` | `2\|B` (noir gagne) |
| **3** | Abandon | `3` | `3` |
| **-1** | OK | `-1` | `-1` |
| **-3** | Coup illégal | `-3` | `-3` |

### Exemple de session TCP :
```bash
# Connexion
Serveur → Client: "-1|P1"

# Initialisation  
Client → Serveur: "0"
Serveur → Client: "-1"

# Jeu
Client → Serveur: "1|D3|B"
Serveur → Broadcast: "1|D3|B"
```

## 🐳 Déploiement Docker

```bash
# Build et lancement
docker-compose up --build

# Accès: http://localhost:4322
```

## 📖 Règles du Jeu

1. **Les noirs commencent** toujours
2. **Coup valide** : Doit encadrer des pions adverses
3. **Retournement** : Tous les pions encadrés changent de couleur
4. **Passer** : Si aucun coup valide disponible
5. **Fin** : Plateau plein ou aucun joueur ne peut jouer
6. **Victoire** : Joueur avec le plus de pions

## 🛠️ Développement

### Structure du projet
```
projet_final/
├── app.py              # Serveur principal
├── src/                # Moteur de jeu et IA
│   ├── othello_engine.py
│   ├── othello_ai.c    # IA optimisée C
│   └── othello_ai_wrapper.py
├── static/             # Interface web
├── templates/          # Pages HTML
├── requirements.txt    # Dépendances
└── README.md          # Cette documentation
```

### Tests
```bash
# Test IA
python -c "from src.othello_engine import HardAI; print('IA OK')"

# Test serveur
curl http://localhost:4322
```

## 🔧 Configuration Système

### Dépendances
- **Python 3.7+**
- **Flask** + **Flask-SocketIO**
- **Extension C** (optionnelle, améliore les performances IA)

### Compatibilité
- ✅ **Windows** (avec Visual Studio Build Tools pour IA C)
- ✅ **Linux** (avec build-essential pour IA C)  
- ✅ **MacOS** (avec Xcode tools pour IA C)
- ✅ **Raspberry Pi** (ARM compatible)

## 📝 Licence

MIT License - Voir `LICENSE` pour détails.

## 👥 Contribution

1. Fork le projet
2. Créer une branche (`git checkout -b feature/nouvelle-fonctionnalite`)
3. Commit (`git commit -m 'Ajouter nouvelle fonctionnalité'`)
4. Push (`git push origin feature/nouvelle-fonctionnalite`)
5. Pull Request

---

🎉 **Projet prêt à l'emploi** - Lancez `python app.py` et amusez-vous !

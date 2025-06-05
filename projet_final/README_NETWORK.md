# 🌐 Communication Réseau Othello - Guide Technique

## ✅ **Problème Résolu**

**Avant :** Le code simulait la communication réseau - aucun vrai jeu en ligne possible  
**Maintenant :** Vraie communication TCP avec bridge WebSocket pour compatibilité web

## 🏗️ **Architecture**

```
Client JavaScript (navigateur)
       ↓ WebSocket
Flask-SocketIO Server (bridge)
       ↓ TCP Socket
TCP Server Othello
       ↓ TCP Socket  
Client TCP (Python/C/Java/etc.)
```

## 🎯 **Protocole TCP Générique**

Le serveur utilise des **sockets TCP bruts** avec ce format :
```
[4 bytes longueur][Message JSON]
```

### Messages supportés :
```json
{"type": "init_game"}
{"type": "move", "move": "A3", "player": "B"}
{"type": "resign"}
{"type": "timeout"}
```

### Réponses :
```json
{"type": "role_assigned", "role": "P1"}
{"type": "game_ready", "message": "Game initialized"}
{"type": "opponent_move", "move": "A3", "player": "B", "board_state": [...]}
{"type": "illegal_move", "message": "Invalid move"}
{"type": "opponent_resigned"}
```

## 🚀 **Utilisation**

### 1. **Installer les dépendances**
```bash
pip install flask flask-socketio
```

### 2. **Lancer le serveur**
```bash
python app.py
```
Le serveur démarre sur `http://localhost:4322`

### 3. **Test avec client web**
1. Aller sur `http://localhost:4322/online`
2. Choisir "Host Game" (créer serveur)
3. Noter l'IP:Port affiché
4. Sur une autre machine/navigateur : "Join Game" avec l'IP:Port

### 4. **Test avec client TCP Python**
```bash
# Terminal 1: Lancer le serveur web et créer un serveur TCP
python app.py

# Terminal 2: Tester avec le client TCP
python test_tcp_client.py localhost 4321
```

### 5. **Test avec client TCP C/C++**
```c
// Exemple de connexion TCP en C
int sock = socket(AF_INET, SOCK_STREAM, 0);
struct sockaddr_in server;
server.sin_family = AF_INET;
server.sin_addr.s_addr = inet_addr("192.168.1.100");
server.sin_port = htons(4321);
connect(sock, (struct sockaddr*)&server, sizeof(server));

// Envoyer un message
char* msg = "{\"type\": \"init_game\"}";
char header[5];
sprintf(header, "%04d", strlen(msg));
send(sock, header, 4, 0);
send(sock, msg, strlen(msg), 0);
```

## 🔧 **Test de la Communication**

### Scénario de test complet :

1. **Démarrer le serveur Flask**
   ```bash
   python app.py
   ```

2. **Créer une partie depuis le web**
   - Ouvrir `http://localhost:4322/online`
   - Cliquer "Host Game"
   - Noter l'IP affichée (ex: `192.168.1.100:4321`)

3. **Se connecter avec un client TCP**
   ```bash
   python test_tcp_client.py 192.168.1.100 4321
   ```

4. **Jouer depuis les deux interfaces**
   - Web : Cliquer sur le plateau
   - TCP : Taper `move A3 B`

## 🌍 **Connexion Réseau Local**

### Pour jouer sur le réseau local :

1. **Obtenir votre IP locale**
   ```bash
   # Windows
   ipconfig
   
   # Linux/Mac  
   ifconfig
   ```

2. **Démarrer le serveur**
   ```bash
   python app.py
   ```

3. **Partager l'adresse**
   - L'interface web affiche automatiquement votre IP
   - Exemple : `192.168.1.100:4321`

4. **L'adversaire se connecte**
   - Via web : `http://votre-ip:4322/online` puis "Join Game"
   - Via TCP : Tout client TCP vers `votre-ip:4321`

## 🐛 **Dépannage**

### "Connection failed"
- Vérifier que le port 4321 et 4322 ne sont pas bloqués
- Désactiver temporairement le firewall pour tester
- Vérifier que l'IP est correcte

### "WebSocket error"
- S'assurer que Flask-SocketIO est installé
- Vérifier la console du navigateur pour plus de détails

### "TCP connection timeout"  
- Le serveur TCP est-il démarré ?
- L'IP/Port sont-ils corrects ?
- Problème de firewall ?

## 📝 **Logs de Communication**

L'interface web affiche tous les messages échangés dans la section "Communication Log" pour faciliter le débogage.

## 🎮 **Protocole de Jeu**

### Rôles :
- **P1** : Premier joueur (Noir) - commence
- **P2** : Deuxième joueur (Blanc)

### Notation des coups :
- Format : `A1` à `H8` (colonne + ligne)
- Exemple : `D3`, `E6`, etc.

### Couleurs :
- `B` : Noir (Black)
- `W` : Blanc (White)

---

**✅ Maintenant la communication fonctionne vraiment !** 🎉 
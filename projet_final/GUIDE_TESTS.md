# 🎮 Guide des Tests de Compatibilité Othello - Protocole Amélioré

## 🎯 Objectif

Valider que votre serveur Python respecte le protocole amélioré avec timeouts de 60s, gestion d'erreurs avec comptage, et récupération de coups perdus.

## 🚀 Démarrage Rapide

```bash
# Lancer l'interface de test interactive
python run_tests.py
```

## 📋 Tests Disponibles

### 1️⃣ Test Normal
- **But**: Vérifier communication standard
- **Action**: Client IA vs votre serveur
- **Succès**: Partie complète sans erreur

```bash
python test_client.py 192.168.1.171 4321 0
```

### 2️⃣ Test Erreurs
- **But**: Tester gestion d'erreurs
- **Action**: Envoie délibérément coups invalides (Z9)
- **Succès**: Serveur rejette avec code `-3`

```bash
python test_client.py 192.168.1.171 4321 1
```

### 3️⃣ Test Timeout
- **But**: Tester robustesse temporelle
- **Action**: Client simule non-réponse
- **Succès**: Serveur gère timeout proprement

```bash
python test_client.py 192.168.1.171 4321 2
```

### 4️⃣ Serveur Test
- **But**: Serveur de référence avec IA
- **Action**: Compare avec implémentation standard
- **Port**: 4322 (différent de votre app.py)

```bash
python test_server.py 4322
```

## 🔌 Protocole de Communication

### Messages Client → Serveur

```
0              - Initialiser le jeu
1|move|player  - Jouer un coup (ex: 1|D3|W)
3              - Abandonner
4              - Déclarer timeout
```

### Messages Serveur → Client

```
-1             - OK (jeu initialisé)
1|move|player  - Coup joué (ex: 1|E4|B)
2|winner       - Fin de jeu (ex: 2|B, 2|W, 2|NONE)
4              - Signal timeout (1 minute)
-3             - Coup illégal
-2             - Erreur serveur
-5             - Message mal compris
-6|move|player - Récupération coup perdu
-7             - Abandon automatique (2 erreurs identiques)
```

## 🧪 Scénarios de Test

### Scénario Normal ✅
```
Client → Serveur: "0"
Serveur → Client: "-1"
Serveur → Client: "1|D3|B"
Client → Serveur: "1|C4|W"
Serveur → Client: "1|C4|W"
...
Serveur → Client: "2|B"  (Fin)
```

### Scénario Erreur 🚫
```
Client → Serveur: "0"
Serveur → Client: "-1"
Serveur → Client: "1|D3|B"
Client → Serveur: "1|Z9|W"  (Coup invalide)
Serveur → Client: "-3"     (Rejet)
Client → Serveur: "1|C4|W" (Retry)
...
```

### Scénario Timeout ⏰
```
Client → Serveur: "0"
Serveur → Client: "-1"
Serveur → Client: "1|D3|B"
[Client ne répond pas pendant 10s]
Serveur détecte timeout...
```

## ✅ Critères de Validation

### Connexion
- [ ] TCP socket établi
- [ ] Pas d'erreur de connexion
- [ ] Handshake initial réussi

### Initialisation
- [ ] Message `0` envoyé
- [ ] Réponse `-1` reçue
- [ ] Premier coup IA reçu

### Échange de Coups
- [ ] Format `1|move|player` respecté
- [ ] Coups valides acceptés
- [ ] Coups invalides rejetés (`-3`)

### Gestion d'Erreurs
- [ ] Messages malformés → `-5`
- [ ] Erreurs serveur → `-2`
- [ ] Récupération après erreur

### Fin de Jeu
- [ ] Message `2|winner` envoyé
- [ ] Gagnant correct (B/W/NONE)
- [ ] Connexion fermée proprement

## 🏃‍♂️ Utilisation

### Prérequis
1. Votre serveur `app.py` démarré sur port 4321
2. Python 3.6+ installé
3. Fichiers de test présents

### Test Rapide
```bash
# Terminal 1: Démarrer votre serveur
python app.py

# Terminal 2: Lancer un test
python run_tests.py
# Ou directement:
python test_client.py
```

### Test Serveur de Référence
```bash
# Terminal 1: Serveur de référence
python test_server.py

# Terminal 2: Votre client
python test_client.py 192.168.1.171 4322
```

## 🔧 Dépannage

### Erreur "Connexion refusée"
- Vérifiez que `python app.py` tourne
- Port 4321 libre et accessible
- Firewall n'bloque pas

### Messages dupliqués
- Bridge WebSocket-TCP configuré correctement
- Exclusion des connexions localhost

### Timeout constant
- Vérifiez logique du `"0"` message
- Auto-envoi après 3 secondes côté client

## 📊 Logs de Test

Les tests génèrent des logs détaillés avec émojis:
- 🔗 Connexion
- 📤📨 Messages envoyés/reçus
- ✅❌ Succès/Échecs
- 🤖 Actions IA
- 🏁 Fin de session

## 🌐 Tests Réseau

Pour tester sur réseau distant:
```bash
python test_client.py 192.168.1.100 4321 0
```

## 🎓 Avantages des Tests Python

- ✅ **Portable**: Fonctionne Windows/Mac/Linux
- ✅ **Simple**: Pas de compilation nécessaire
- ✅ **Lisible**: Code source disponible
- ✅ **Flexible**: Modification facile des scénarios
- ✅ **Robuste**: Gestion d'erreurs complète

---

*Ces tests valident l'interopérabilité de votre serveur avec des clients externes, garantissant un protocole standardisé et fiable.* 
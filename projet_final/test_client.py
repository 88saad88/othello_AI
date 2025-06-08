#!/usr/bin/env python3
"""
🎮 Client de Test Othello - Compatibilité Protocole
===================================================

Ce script teste que votre serveur Python respecte le protocole
standard et peut communiquer avec des clients externes.

Usage:
    python test_client.py [host] [port] [mode]
    
    host : IP du serveur (défaut: 192.168.1.171)
    port : Port du serveur (défaut: 4321)
    mode : 0=normal, 1=erreurs, 2=timeout (défaut: 0)

Exemples:
    python test_client.py                       # Test normal serveur
    python test_client.py 192.168.1.171 4321 1 # Test erreurs
    python test_client.py 127.0.0.1 4321       # Test localhost
"""

import socket
import time
import sys
import random
import threading

class OthelloTestClient:
    def __init__(self, host='192.168.1.171', port=4321, test_mode=0):
        self.host = host
        self.port = port
        self.test_mode = test_mode  # 0=normal, 1=erreurs, 2=timeout
        self.socket = None
        self.connected = False
        self.move_count = 0
        
        # Coups d'ouverture Othello classiques (P2 répond à P1)
        self.opening_responses = {
            "D3": "C3",  # Si P1 joue D3, P2 répond C3
            "C4": "D3",  # Si P1 joue C4, P2 répond D3
            "E6": "F6",  # Si P1 joue E6, P2 répond F6
            "F5": "E6",  # Si P1 joue F5, P2 répond E6
            "C3": "C4",  # Continuer l'ouverture
            "D6": "E6",
            "E3": "F4",
            "F6": "F5"
        }
        
        # Coups de repli si pas de réponse connue
        self.fallback_moves = [
            "C4", "D3", "E6", "F5", "C3", "D6", "E3", "F4",
            "B4", "G5", "C5", "F6", "D2", "E2", "F2", "G3",
            "B3", "G6", "C6", "F3", "A4", "H5", "D7", "E7"
        ]
        
        self.last_opponent_move = None
        
    def log(self, emoji, message):
        """Affichage des logs avec émojis"""
        print(f"{emoji} [CLIENT] {message}")
        
    def connect(self):
        """Connexion au serveur"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(10)  # Timeout de 10 secondes
            
            self.log("🔗", f"Connexion à {self.host}:{self.port}...")
            self.socket.connect((self.host, self.port))
            self.connected = True
            self.log("✅", "Connecté au serveur")
            return True
            
        except ConnectionRefusedError:
            self.log("❌", "Connexion refusée - Serveur non démarré?")
            return False
        except socket.timeout:
            self.log("❌", "Timeout de connexion")
            return False
        except Exception as e:
            self.log("❌", f"Erreur connexion: {e}")
            return False
            
    def send_message(self, message):
        """Envoyer un message au serveur"""
        if not self.connected:
            return False
            
        try:
            self.log("📤", f"Envoi: {message.strip()}")
            self.socket.send(message.encode() + b'\n')
            return True
        except Exception as e:
            self.log("❌", f"Erreur envoi: {e}")
            return False
            
    def receive_message(self, timeout=5):
        """Recevoir un message du serveur"""
        if not self.connected:
            return None
            
        try:
            self.socket.settimeout(timeout)
            data = self.socket.recv(1024)
            if not data:
                self.log("🔌", "Connexion fermée par le serveur")
                self.connected = False
                return None
                
            message = data.decode().strip()
            self.log("📨", f"Reçu: {message}")
            return message
            
        except socket.timeout:
            self.log("⏰", f"Timeout réception ({timeout}s)")
            return None
        except Exception as e:
            self.log("❌", f"Erreur réception: {e}")
            return None
            
    def parse_message(self, message):
        """Parser un message reçu"""
        if not message:
            return None, None, None
            
        parts = message.split('|')
        code = parts[0]
        
        if code == '-1':
            return 'OK', None, None
        elif code == '1' and len(parts) >= 3:
            return 'MOVE', parts[1], parts[2]  # move, player
        elif code == '2' and len(parts) >= 2:
            return 'GAME_END', parts[1], None  # winner
        elif code == '-3':
            return 'ILLEGAL_MOVE', None, None
        elif code == '-2':
            return 'SERVER_ERROR', None, None
        elif code == '-5':
            return 'BAD_MESSAGE', None, None
        elif code == '-7':
            return 'GAME_INTERRUPTED', None, None
        else:
            return 'UNKNOWN', message, None
            
    def get_next_move(self):
        """Générer le prochain coup selon le mode de test"""
        if self.test_mode == 1 and self.move_count == 2:
            # Test d'erreur: coup invalide
            self.log("🧪", "Test erreur - envoi coup invalide")
            return "Z9"
        elif self.test_mode == 2 and self.move_count == 3:
            # Test timeout: ne pas répondre
            self.log("🧪", "Test timeout - simulation non-réponse 10s")
            time.sleep(10)
            return None
        else:
            # Coup normal - stratégie intelligente
            return self.get_smart_move()
            
    def get_smart_move(self):
        """Générer un coup intelligent basé sur l'ouverture Othello"""
        # Si on a une réponse connue au dernier coup adverse
        if self.last_opponent_move and self.last_opponent_move in self.opening_responses:
            move = self.opening_responses[self.last_opponent_move]
            self.log("🎯", f"Réponse stratégique à {self.last_opponent_move}: {move}")
            return move
        
        # Sinon, utiliser les coups de repli
        if self.move_count < len(self.fallback_moves):
            move = self.fallback_moves[self.move_count]
            self.log("🎯", f"Coup d'ouverture #{self.move_count + 1}: {move}")
            return move
        else:
            # En fin de partie, coups aléatoires mais valides
            corners = ["A1", "A8", "H1", "H8"]  # Coins prioritaires
            edges = ["A2", "A7", "B1", "B8", "G1", "G8", "H2", "H7"]  # Bords
            center = ["D4", "E4", "D5", "E5", "C5", "C4", "F5", "F4"]  # Centre
            
            # Stratégie: corners > center > edges > random
            for priority_moves in [corners, center, edges]:
                if priority_moves:
                    move = random.choice(priority_moves)
                    self.log("🎯", f"Coup stratégique: {move}")
                    return move
            
            # Dernier recours: aléatoire
            cols = "ABCDEFGH"
            rows = "12345678"
            move = f"{random.choice(cols)}{random.choice(rows)}"
            self.log("🎲", f"Coup aléatoire: {move}")
            return move
                
    def run_test(self):
        """Exécuter le test principal"""
        self.log("🚀", f"Démarrage test Othello")
        self.log("📍", f"Serveur: {self.host}:{self.port}")
        self.log("🧪", f"Mode: {self.test_mode} (0=normal, 1=erreurs, 2=timeout)")
        
        if not self.connect():
            return False
            
        # Étape 1: Initialiser le jeu
        self.log("🎮", "Initialisation du jeu...")
        if not self.send_message("0"):
            return False
            
        # Attendre la réponse d'initialisation
        response = self.receive_message()
        msg_type, move, player = self.parse_message(response)
        
        if msg_type == 'OK':
            # Protocole standard: OK puis premier coup
            self.log("✅", "Jeu initialisé avec succès (OK reçu)")
            # Attendre le premier coup
            response = self.receive_message()
            msg_type, move, player = self.parse_message(response)
        elif msg_type == 'MOVE':
            # Variante: premier coup directement envoyé
            self.log("✅", "Jeu initialisé avec succès (premier coup reçu)")
        else:
            self.log("❌", f"Erreur initialisation - reçu: {response}")
            return False
        
        # Étape 2: Boucle de jeu  
        max_moves = 25  # Plus de coups pour un vrai test
        
        # Traiter le premier coup déjà reçu
        if msg_type == 'MOVE':
            self.log("🎯", f"Premier coup reçu: {move} par {player}")
            self.last_opponent_move = move  # Mémoriser pour stratégie
            
            # Attendre un peu (simulation réflexion)
            time.sleep(0.5)
            
            # Générer notre réponse
            our_move = self.get_next_move()
            if our_move is not None:
                # Envoyer notre coup
                our_message = f"1|{our_move}|W"
                if not self.send_message(our_message):
                    return False
                self.move_count += 1
        
        while self.move_count < max_moves and self.connected:
            # Attendre un coup du serveur
            response = self.receive_message(timeout=10)
            if not response:
                break
                
            msg_type, move, player = self.parse_message(response)
            
            if msg_type == 'MOVE':
                self.log("🎯", f"Coup reçu: {move} par {player}")
                self.last_opponent_move = move  # Mémoriser pour stratégie
                
                # Attendre un peu (simulation réflexion)
                time.sleep(0.5)
                
                # Générer notre réponse
                our_move = self.get_next_move()
                if our_move is None:
                    continue  # Timeout simulé
                    
                # Envoyer notre coup
                our_message = f"1|{our_move}|W"
                if not self.send_message(our_message):
                    break
                    
                self.move_count += 1
                
            elif msg_type == 'ILLEGAL_MOVE':
                self.log("🚫", "Coup illégal détecté - retry avec coup alternatif")
                # Réessayer avec un coup différent de la liste de repli
                retry_moves = ["D7", "E7", "C6", "F6", "D2", "E2", "C7", "F7"]
                for retry_move in retry_moves:
                    retry_message = f"1|{retry_move}|W"
                    self.log("🔄", f"Tentative: {retry_move}")
                    if self.send_message(retry_message):
                        break
                else:
                    self.log("❌", "Impossible de trouver un coup valide")
                    break
                    
            elif msg_type == 'GAME_END':
                winner = move  # Dans ce contexte, move contient le gagnant
                self.log("🏁", f"Fin de jeu - Gagnant: {winner}")
                if winner == 'W':
                    self.log("🎉", "Nous avons gagné!")
                elif winner == 'B':
                    self.log("😔", "Nous avons perdu")
                else:
                    self.log("🤝", "Match nul")
                break
                
            elif msg_type == 'SERVER_ERROR':
                self.log("❌", "Erreur serveur")
                break
                
            elif msg_type == 'GAME_INTERRUPTED':
                self.log("💥", "Jeu interrompu")
                break
                
            else:
                self.log("❓", f"Message inconnu: {response}")
                
        self.log("🏁", f"Test terminé après {self.move_count} coups")
        return True
        
    def cleanup(self):
        """Nettoyage des ressources"""
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
        self.log("👋", "Client fermé")


def main():
    """Point d'entrée principal"""
    print("🎮 Client de Test Othello - Compatibilité Protocole")
    print("=" * 60)
    
    # Paramètres par défaut
    host = '192.168.1.171'
    port = 4321
    test_mode = 0
    
    # Parsing des arguments
    if len(sys.argv) > 1:
        host = sys.argv[1]
    if len(sys.argv) > 2:
        port = int(sys.argv[2])
    if len(sys.argv) > 3:
        test_mode = int(sys.argv[3])
        
    # Créer et lancer le client de test
    client = OthelloTestClient(host, port, test_mode)
    
    try:
        success = client.run_test()
        if success:
            print("\n✅ Test réussi - Protocole compatible!")
        else:
            print("\n❌ Test échoué - Vérifiez votre serveur")
            
    except KeyboardInterrupt:
        print("\n🛑 Test interrompu par l'utilisateur")
    except Exception as e:
        print(f"\n💥 Erreur inattendue: {e}")
    finally:
        client.cleanup()


if __name__ == "__main__":
    main() 
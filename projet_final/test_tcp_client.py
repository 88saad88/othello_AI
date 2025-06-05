#!/usr/bin/env python3
"""
🎮 Client TCP Othello - Protocole Standard
Teste la communication TCP avec le format protocole officiel: {code}|{arg1}|{arg2}|...
"""

import socket
import threading
import time
import sys

class ProtocolOthelloClient:
    def __init__(self, host='localhost', port=4321):
        self.host = host
        self.port = port
        self.socket = None
        self.connected = False
        self.role = None
        self.game_over = False
        
    def connect(self):
        """Se connecter au serveur TCP"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            self.connected = True
            
            print(f"🎯 Connecté au serveur {self.host}:{self.port}")
            print("📋 Utilisation du protocole: {code}|{arg1}|{arg2}|...")
            print("=" * 50)
            
            # Démarrer le thread de réception
            receive_thread = threading.Thread(target=self.receive_messages)
            receive_thread.daemon = True
            receive_thread.start()
            
            return True
            
        except Exception as e:
            print(f"❌ Échec de connexion: {e}")
            return False
    
    def receive_messages(self):
        """Recevoir les messages du serveur (format protocole)"""
        while self.connected:
            try:
                # Lire jusqu'au \n
                message_data = b''
                while True:
                    chunk = self.socket.recv(1)
                    if not chunk:
                        break
                    if chunk == b'\n':
                        break
                    message_data += chunk
                
                if not message_data:
                    break
                
                message = message_data.decode().strip()
                self.handle_protocol_message(message)
                
            except Exception as e:
                if self.connected:
                    print(f"✗ Erreur de réception: {e}")
                break
        
        print("🔌 Connexion fermée")
    
    def handle_protocol_message(self, message):
        """Traiter un message du protocole"""
        print(f"📨 Reçu: {message}")
        
        parts = message.split('|')
        if not parts:
            return
        
        try:
            code = int(parts[0])
        except ValueError:
            print(f"❌ Code invalide: {parts[0]}")
            return
        
        if code == -1:  # OK
            if len(parts) > 1:
                self.role = parts[1]
                print(f"🎭 Rôle assigné: {self.role}")
            else:
                print("✅ OK reçu")
                
        elif code == 1:  # Move
            if len(parts) == 3:
                move = parts[1]
                player = parts[2]
                print(f"👤 Coup adversaire: {move} par {player}")
            
        elif code == 2:  # End game
            if len(parts) > 1:
                winner = parts[1]
                if winner == "NONE":
                    print("🤝 Match nul!")
                else:
                    print(f"🏆 Fin de partie! Gagnant: {winner}")
            else:
                print("🏁 Fin de partie!")
            self.game_over = True
            
        elif code == -2:  # Internal error
            print("💥 Erreur interne du serveur")
            
        elif code == -3:  # Illegal move
            print("❌ Coup illégal!")
            
        elif code == -5:  # Message misunderstood
            print("❓ Message non compris par le serveur")
            
        elif code == -6:  # Move lost
            if len(parts) == 3:
                move = parts[1]
                player = parts[2]
                print(f"📡 Message perdu détecté: {move} par {player}")
            
        elif code == -7:  # Game aborted
            print("🚫 Partie abandonnée")
            self.game_over = True
            
        else:
            print(f"❓ Code inconnu: {code}")
    
    def send_protocol_message(self, message):
        """Envoyer un message protocole"""
        if not self.connected:
            print("✗ Pas connecté au serveur")
            return False
        
        try:
            # Formatage selon le protocole: message + \n
            formatted_message = message + '\n'
            self.socket.send(formatted_message.encode())
            print(f"📤 Envoyé: {message}")
            return True
            
        except Exception as e:
            print(f"✗ Erreur d'envoi: {e}")
            return False
    
    def init_game(self):
        """Initialiser le jeu (code 0)"""
        return self.send_protocol_message("0")
    
    def make_move(self, move, player):
        """Faire un coup (code 1)"""
        move = move.upper()
        player = player.upper()
        return self.send_protocol_message(f"1|{move}|{player}")
    
    def skip_turn(self, player):
        """Passer son tour (code 1 avec NONE)"""
        player = player.upper()
        return self.send_protocol_message(f"1|NONE|{player}")
    
    def end_game(self, winner):
        """Déclarer la fin de partie (code 2)"""
        winner = winner.upper()
        return self.send_protocol_message(f"2|{winner}")
    
    def resign(self):
        """Abandonner (code 3)"""
        return self.send_protocol_message("3")
    
    def claim_timeout(self):
        """Réclamer un timeout (code 4)"""
        return self.send_protocol_message("4")
    
    def send_ok(self):
        """Envoyer OK (code -1)"""
        return self.send_protocol_message("-1")
    
    def send_illegal_move(self):
        """Signaler coup illégal (code -3)"""
        return self.send_protocol_message("-3")
    
    def send_misunderstood(self):
        """Signaler message non compris (code -5)"""
        return self.send_protocol_message("-5")
    
    def disconnect(self):
        """Se déconnecter"""
        self.connected = False
        if self.socket:
            self.socket.close()

def main():
    """Fonction principale - test interactif"""
    host = sys.argv[1] if len(sys.argv) > 1 else 'localhost'
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 4321
    
    client = ProtocolOthelloClient(host, port)
    
    if not client.connect():
        return
    
    print("\n🎮 Client TCP Othello - Protocole Standard")
    print("💡 Commandes disponibles:")
    print("   init          - Initialiser le jeu (0)")
    print("   move A3 B     - Jouer coup A3 en tant que Black (1|A3|B)")
    print("   skip B        - Passer son tour en tant que Black (1|NONE|B)")
    print("   end B         - Déclarer victoire de Black (2|B)")
    print("   end NONE      - Déclarer match nul (2|NONE)")
    print("   resign        - Abandonner (3)")
    print("   timeout       - Réclamer timeout (4)")
    print("   ok            - Envoyer OK (-1)")
    print("   illegal       - Signaler coup illégal (-3)")
    print("   misunderstood - Signaler message non compris (-5)")
    print("   quit          - Quitter")
    print("=" * 50)
    
    # Test automatique simple
    if len(sys.argv) > 3 and sys.argv[3] == 'auto':
        print("🤖 Mode test automatique...")
        time.sleep(1)
        
        print("\n1. Initialisation du jeu...")
        client.init_game()
        time.sleep(2)
        
        print("\n2. Premier coup: D3 par Black...")
        client.make_move("D3", "B")
        time.sleep(2)
        
        print("\n3. Deuxième coup: C3 par White...")
        client.make_move("C3", "W")
        time.sleep(2)
        
        print("\n4. Test - coup illégal: Z9 par Black...")
        client.make_move("Z9", "B")
        time.sleep(2)
        
        print("\n5. Abandon...")
        client.resign()
        time.sleep(2)
        
        client.disconnect()
        return
    
    # Mode interactif
    try:
        while client.connected and not client.game_over:
            try:
                command = input("\n> ").strip().lower()
                
                if command == 'quit':
                    break
                elif command == 'init':
                    client.init_game()
                elif command.startswith('move '):
                    parts = command.split()
                    if len(parts) == 3:
                        move, player = parts[1], parts[2]
                        client.make_move(move, player)
                    else:
                        print("Usage: move A3 B")
                elif command.startswith('skip '):
                    parts = command.split()
                    if len(parts) == 2:
                        player = parts[1]
                        client.skip_turn(player)
                    else:
                        print("Usage: skip B")
                elif command.startswith('end '):
                    parts = command.split()
                    if len(parts) == 2:
                        winner = parts[1]
                        client.end_game(winner)
                    else:
                        print("Usage: end B (ou end NONE pour nul)")
                elif command == 'resign':
                    client.resign()
                elif command == 'timeout':
                    client.claim_timeout()
                elif command == 'ok':
                    client.send_ok()
                elif command == 'illegal':
                    client.send_illegal_move()
                elif command == 'misunderstood':
                    client.send_misunderstood()
                elif command == 'help':
                    print("Commands: init, move A3 B, skip B, end B, resign, timeout, ok, illegal, misunderstood, quit")
                else:
                    print("❓ Commande inconnue. Tapez 'help' pour l'aide.")
                    
            except KeyboardInterrupt:
                break
            except EOFError:
                break
                
    finally:
        client.disconnect()
        print("\n👋 Au revoir!")

if __name__ == "__main__":
    main() 
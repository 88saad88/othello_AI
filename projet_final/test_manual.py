#!/usr/bin/env python3
"""
🎮 Client Manuel Othello - Test Interactif
========================================

Client interactif pour tester manuellement votre serveur
et envoyer des messages personnalisés.

Usage:
    python test_manual.py [host] [port]
"""

import socket
import sys
import threading
import time

class ManualOthelloClient:
    def __init__(self, host='192.168.1.171', port=4321):
        self.host = host
        self.port = port
        self.socket = None
        self.connected = False
        self.listening = False
        
    def log(self, emoji, message, prefix="MANUAL"):
        """Affichage des logs"""
        timestamp = time.strftime("%H:%M:%S")
        print(f"{timestamp} {emoji} [{prefix}] {message}")
        
    def connect(self):
        """Connexion au serveur"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(10)
            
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
            
    def listen_server(self):
        """Écouter les messages du serveur en continu"""
        self.listening = True
        while self.listening and self.connected:
            try:
                self.socket.settimeout(1.0)
                data = self.socket.recv(1024)
                if not data:
                    self.log("🔌", "Serveur a fermé la connexion")
                    self.connected = False
                    break
                    
                message = data.decode().strip()
                if message:
                    self.log("📨", f"{message}", "SERVEUR")
                    self.analyze_message(message)
                    
            except socket.timeout:
                continue  # Timeout normal pour vérifier self.listening
            except Exception as e:
                self.log("❌", f"Erreur réception: {e}")
                break
                
    def analyze_message(self, message):
        """Analyser et expliquer le message reçu"""
        parts = message.split('|')
        code = parts[0]
        
        explanations = {
            '-1': "✅ OK - Jeu initialisé",
            '1': f"🎯 COUP - {parts[1] if len(parts) > 1 else '?'} par {parts[2] if len(parts) > 2 else '?'}",
            '2': f"🏁 FIN - Gagnant: {parts[1] if len(parts) > 1 else '?'}",
            '-3': "🚫 COUP ILLÉGAL",
            '-2': "💥 ERREUR SERVEUR",
            '-5': "❓ MESSAGE MAL COMPRIS",
            '-6': "🔄 RÉCUPÉRATION COUP PERDU",
            '-7': "💥 JEU INTERROMPU (2 erreurs)",
            '3': "🏳️ ABANDON",
            '4': "⏰ TIMEOUT (1 minute)"
        }
        
        explanation = explanations.get(code, f"❓ Code inconnu: {code}")
        print(f"      → {explanation}")
        
    def send_message(self, message):
        """Envoyer un message au serveur"""
        if not self.connected:
            self.log("❌", "Non connecté au serveur")
            return False
            
        try:
            self.log("📤", f"{message}", "VOUS")
            self.socket.send(message.encode() + b'\n')
            return True
        except Exception as e:
            self.log("❌", f"Erreur envoi: {e}")
            return False
            
    def show_help(self):
        """Afficher l'aide des commandes"""
        print()
        print("🎮 COMMANDES DISPONIBLES:")
        print("=" * 50)
        print()
        print("📋 PROTOCOLE OTHELLO:")
        print("  0              - Initialiser le jeu")
        print("  1|move|player  - Jouer un coup (ex: 1|D3|W)")
        print("  3              - Abandonner")
        print("  4              - Déclarer timeout (1 minute)")
        print("  -6|1|move|player - Récupérer coup perdu")
        print("  -7             - Abandon après 2 erreurs")
        print()
        print("🎯 EXEMPLES DE COUPS:")
        print("  1|D3|W         - Jouer D3 en tant que White")
        print("  1|C4|B         - Jouer C4 en tant que Black") 
        print("  1|E6|W         - Jouer E6 en tant que White")
        print("  1|F5|B         - Jouer F5 en tant que Black")
        print()
        print("🧪 TESTS D'ERREUR:")
        print("  1|Z9|W         - Coup invalide (hors plateau)")
        print("  1|D3           - Message malformé")
        print("  xyz            - Message incompréhensible")
        print()
        print("⚙️  COMMANDES SPÉCIALES:")
        print("  help           - Afficher cette aide")
        print("  quit           - Quitter")
        print("  clear          - Effacer l'écran")
        print("  status         - État de la connexion")
        print()
        
    def show_status(self):
        """Afficher l'état de la connexion"""
        print()
        print("📊 ÉTAT DE LA CONNEXION:")
        print(f"  🌐 Serveur: {self.host}:{self.port}")
        print(f"  🔗 Connecté: {'✅ Oui' if self.connected else '❌ Non'}")
        print(f"  👂 Écoute: {'✅ Active' if self.listening else '❌ Inactive'}")
        print()
        
    def run_interactive(self):
        """Mode interactif principal"""
        print("🎮 CLIENT MANUEL OTHELLO - Mode Interactif")
        print("=" * 60)
        print()
        print(f"🎯 Serveur cible: {self.host}:{self.port}")
        print("💡 Tapez 'help' pour voir les commandes disponibles")
        print("💡 Tapez 'quit' pour quitter")
        print()
        
        if not self.connect():
            return False
            
        # Démarrer l'écoute en arrière-plan
        listen_thread = threading.Thread(target=self.listen_server, daemon=True)
        listen_thread.start()
        
        try:
            while self.connected:
                try:
                    # Prompt interactif
                    user_input = input("📝 Votre message > ").strip()
                    
                    if not user_input:
                        continue
                        
                    # Commandes spéciales
                    if user_input.lower() == 'quit':
                        break
                    elif user_input.lower() == 'help':
                        self.show_help()
                        continue
                    elif user_input.lower() == 'clear':
                        import os
                        os.system('cls' if os.name == 'nt' else 'clear')
                        continue
                    elif user_input.lower() == 'status':
                        self.show_status()
                        continue
                        
                    # Envoyer le message au serveur
                    if not self.send_message(user_input):
                        break
                        
                except KeyboardInterrupt:
                    print("\n🛑 Interruption clavier")
                    break
                except EOFError:
                    print("\n👋 Fin d'entrée")
                    break
                    
        finally:
            self.cleanup()
            
        return True
        
    def cleanup(self):
        """Nettoyage des ressources"""
        self.listening = False
        self.connected = False
        
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
                
        self.log("👋", "Client fermé")


def main():
    """Point d'entrée principal"""
    print("🎮 Client Manuel Othello - Test Interactif")
    print("=" * 60)
    
    # Paramètres par défaut
    host = '192.168.1.171'
    port = 4321
    
    # Parsing des arguments
    if len(sys.argv) > 1:
        host = sys.argv[1]
    if len(sys.argv) > 2:
        port = int(sys.argv[2])
        
    print(f"🎯 Configuration: {host}:{port}")
    print()
    
    # Créer et lancer le client manuel
    client = ManualOthelloClient(host, port)
    
    try:
        client.run_interactive()
    except Exception as e:
        print(f"💥 Erreur inattendue: {e}")


if __name__ == "__main__":
    main() 
#!/usr/bin/env python3
"""
🏁 Serveur de Test Othello - IA Automatique
==========================================

Serveur de référence avec IA qui peut accepter des connexions
de clients externes pour tester la compatibilité du protocole.

Usage:
    python test_server.py [port]
    
    port : Port d'écoute (défaut: 4322)

Fonctionnement:
    - P1 (Black) joué automatiquement par l'IA du serveur
    - P2 (White) joué par le client qui se connecte
    - Protocole complet implémenté
"""

import socket
import time
import sys
import random
import threading
from datetime import datetime

class SimpleAI:
    """IA simple pour jouer automatiquement P1 (Black)"""
    
    def __init__(self):
        # Ouverture classique Othello pour P1 (Black)
        self.opening_sequence = [
            "D3",  # Coup d'ouverture classique
            "C4",  # Réponse standard
            "E6",  # Continuation
            "F5",  # Extension
            "C3",  # Contrôle de coin
            "D6",  # Consolidation
            "E3",  # Centre
            "F4",  # Equilibre
            "B4",  # Expansion
            "G5",  # Contrôle
            "C5",  # Position forte
            "F6"   # Développement
        ]
        self.move_count = 0
        self.last_client_move = None
        
    def get_move(self):
        """Générer un coup IA intelligent"""
        if self.move_count < len(self.opening_sequence):
            move = self.opening_sequence[self.move_count]
            self.move_count += 1
            return move
        else:
            # Stratégie en milieu/fin de partie
            strategic_moves = [
                # Coins (priorité maximale)
                "A1", "A8", "H1", "H8",
                # Bords sûrs
                "A3", "A6", "C1", "C8", "F1", "F8", "H3", "H6",
                # Centre étendu
                "D2", "E2", "D7", "E7", "B3", "B6", "G3", "G6"
            ]
            
            # Choisir un coup stratégique
            move = random.choice(strategic_moves)
            self.move_count += 1
            return move


class OthelloTestServer:
    """Serveur de test Othello avec IA automatique"""
    
    def __init__(self, port=4322):
        self.port = port
        self.server_socket = None
        self.client_socket = None
        self.client_address = None
        self.ai = SimpleAI()
        self.game_active = False
        self.move_count = 0
        
    def log(self, emoji, message):
        """Affichage des logs avec timestamp"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"{timestamp} {emoji} [SERVER] {message}")
        
    def start_server(self):
        """Démarrer le serveur"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind(('0.0.0.0', self.port))
            self.server_socket.listen(1)
            
            self.log("🚀", f"Serveur démarré sur port {self.port}")
            self.log("🤖", "P1 (Black) sera joué automatiquement par l'IA")
            self.log("👤", "P2 (White) sera joué par le client qui se connecte")
            self.log("👂", "En attente de connexion...")
            
            return True
            
        except Exception as e:
            self.log("❌", f"Erreur démarrage serveur: {e}")
            return False
            
    def wait_for_client(self):
        """Attendre une connexion client"""
        try:
            self.client_socket, self.client_address = self.server_socket.accept()
            self.log("🔗", f"Client connecté: {self.client_address}")
            return True
            
        except Exception as e:
            self.log("❌", f"Erreur acceptation client: {e}")
            return False
            
    def send_to_client(self, message):
        """Envoyer un message au client"""
        if not self.client_socket:
            return False
            
        try:
            self.log("📤", f"→ Client: {message.strip()}")
            self.client_socket.send(message.encode() + b'\n')
            return True
        except Exception as e:
            self.log("❌", f"Erreur envoi: {e}")
            return False
            
    def receive_from_client(self, timeout=30):
        """Recevoir un message du client"""
        if not self.client_socket:
            return None
            
        try:
            self.client_socket.settimeout(timeout)
            data = self.client_socket.recv(1024)
            if not data:
                self.log("🔌", "Client déconnecté")
                return None
                
            message = data.decode().strip()
            self.log("📨", f"← Client: {message}")
            return message
            
        except socket.timeout:
            self.log("⏰", f"Timeout client ({timeout}s)")
            return None
        except Exception as e:
            self.log("❌", f"Erreur réception: {e}")
            return None
            
    def parse_client_message(self, message):
        """Parser un message du client"""
        if not message:
            return None, None, None
            
        parts = message.split('|')
        code = parts[0]
        
        if code == '0':
            return 'INIT', None, None
        elif code == '1' and len(parts) >= 3:
            return 'MOVE', parts[1], parts[2]  # move, player
        elif code == '3':
            return 'RESIGN', None, None
        elif code == '4':
            return 'TIMEOUT', None, None
        else:
            return 'UNKNOWN', message, None
            
    def is_valid_move(self, move, player):
        """Validation simple des coups (pour le test)"""
        if move == "NONE":
            return True
            
        if len(move) != 2:
            return False
            
        col, row = move[0], move[1]
        if col not in "ABCDEFGH" or row not in "12345678":
            return False
            
        # Pour simplifier, on accepte tous les coups valides syntaxiquement
        return True
        
    def check_game_over(self):
        """Vérifier fin de jeu (simplifié pour test)"""
        # Fin après 30 coups pour un test plus réaliste
        if self.move_count >= 30:
            # Simuler un résultat basé sur qui a joué le mieux
            if self.move_count % 2 == 0:
                # Nombres pairs = avantage IA (Black)
                outcomes = ['B', 'W', 'NONE']
                weights = [0.4, 0.3, 0.3]  # 40% B, 30% W, 30% NONE
            else:
                # Nombres impairs = avantage Client (White)  
                outcomes = ['B', 'W', 'NONE']
                weights = [0.3, 0.4, 0.3]  # 30% B, 40% W, 30% NONE
            
            return random.choices(outcomes, weights=weights)[0]
        return None
        
    def handle_client_message(self, message):
        """Traiter un message du client"""
        msg_type, move, player = self.parse_client_message(message)
        
        if msg_type == 'INIT':
            # Initialiser le jeu
            self.log("🎮", "Initialisation du jeu...")
            self.game_active = True
            self.move_count = 0
            
            # Envoyer OK
            self.send_to_client("-1")
            
            # IA joue le premier coup automatiquement
            time.sleep(1)  # Simuler réflexion
            ai_move = self.ai.get_move()
            self.log("🤖", f"IA joue: {ai_move}")
            self.send_to_client(f"1|{ai_move}|B")
            
        elif msg_type == 'MOVE':
            if not self.game_active:
                self.send_to_client("-2")  # Erreur: jeu non actif
                return
                
            # Valider le coup
            if not self.is_valid_move(move, player):
                self.log("🚫", f"Coup invalide: {move}")
                self.send_to_client("-3")  # Coup illégal
                return
                
            # Vérifier que c'est le bon joueur (White)
            if player != 'W':
                self.log("🚫", f"Mauvais joueur: {player} (attendu W)")
                self.send_to_client("-3")  # Coup illégal
                return
                
            self.log("✅", f"Coup accepté: {move} par {player}")
            self.move_count += 1
            
            # Envoyer confirmation du coup
            self.send_to_client(f"1|{move}|{player}")
            
            # Vérifier fin de jeu
            winner = self.check_game_over()
            if winner:
                self.log("🏁", f"Fin de jeu - Gagnant: {winner}")
                self.send_to_client(f"2|{winner}")
                self.game_active = False
                return
                
            # IA joue automatiquement
            time.sleep(0.5)  # Simuler réflexion
            ai_move = self.ai.get_move()
            self.log("🤖", f"IA joue: {ai_move}")
            self.send_to_client(f"1|{ai_move}|B")
            
            # Vérifier à nouveau fin de jeu
            winner = self.check_game_over()
            if winner:
                self.log("🏁", f"Fin de jeu - Gagnant: {winner}")
                self.send_to_client(f"2|{winner}")
                self.game_active = False
                
        elif msg_type == 'RESIGN':
            self.log("🏳️", "Client abandonne")
            self.send_to_client("2|B")  # IA gagne
            self.game_active = False
            
        elif msg_type == 'TIMEOUT':
            self.log("⏰", "Client déclare timeout")
            self.send_to_client("2|W")  # Client gagne par timeout
            self.game_active = False
            
        else:
            self.log("❓", f"Message inconnu: {message}")
            self.send_to_client("-5")  # Message mal compris
            
    def run_game_session(self):
        """Exécuter une session de jeu"""
        self.log("🎯", "Session de jeu démarrée")
        
        while True:
            message = self.receive_from_client()
            if not message:
                break
                
            self.handle_client_message(message)
            
            if not self.game_active and self.move_count > 0:
                self.log("🏁", "Session terminée")
                break
                
    def cleanup(self):
        """Nettoyage des ressources"""
        if self.client_socket:
            try:
                self.client_socket.close()
            except:
                pass
                
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass
                
        self.log("👋", "Serveur fermé")
        
    def run(self):
        """Boucle principale du serveur"""
        if not self.start_server():
            return False
            
        try:
            while True:
                if not self.wait_for_client():
                    break
                    
                self.run_game_session()
                
                # Fermer la connexion client
                if self.client_socket:
                    self.client_socket.close()
                    self.client_socket = None
                    
                self.log("👂", "En attente de nouvelle connexion...")
                
        except KeyboardInterrupt:
            self.log("🛑", "Arrêt demandé par l'utilisateur")
        except Exception as e:
            self.log("💥", f"Erreur inattendue: {e}")
        finally:
            self.cleanup()
            
        return True


def main():
    """Point d'entrée principal"""
    print("🏁 Serveur de Test Othello - IA Automatique")
    print("=" * 50)
    
    # Paramètres par défaut
    port = 4322
    
    # Parsing des arguments
    if len(sys.argv) > 1:
        port = int(sys.argv[1])
        
    print(f"📍 Port: {port}")
    print(f"🤖 IA joue P1 (Black) automatiquement")
    print(f"👤 Client joue P2 (White)")
    print()
    
    # Créer et lancer le serveur
    server = OthelloTestServer(port)
    
    try:
        server.run()
    except Exception as e:
        print(f"💥 Erreur fatale: {e}")


if __name__ == "__main__":
    main() 
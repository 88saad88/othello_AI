#!/usr/bin/env python3
"""
🎮 Test Protocole Amélioré Othello
=================================

Script pour tester les nouvelles fonctionnalités de protocole :
- Timeouts de 60 secondes (code 4)
- Gestion d'erreurs avec comptage (abandon avec -7 après 2 erreurs)  
- Récupération de coups perdus (code -6)
- Codes d'erreur améliorés

Usage:
    python test_enhanced_protocol.py [host] [port] [test_type]
    
    test_type: 
    - timeout: Test timeout de 60s
    - errors: Test 2 erreurs identiques = abandon
    - recovery: Test récupération coup perdu
    - normal: Test normal avec timeouts
"""

import socket
import time
import sys
import threading

class EnhancedProtocolTester:
    def __init__(self, host='192.168.1.171', port=4321, test_type='normal'):
        self.host = host
        self.port = port
        self.test_type = test_type
        self.socket = None
        self.connected = False
        
    def log(self, emoji, message):
        timestamp = time.strftime("%H:%M:%S")
        print(f"{timestamp} {emoji} [TEST] {message}")
        
    def connect(self):
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(10)
            
            self.log("🔗", f"Connexion à {self.host}:{self.port}...")
            self.socket.connect((self.host, self.port))
            self.connected = True
            self.log("✅", "Connecté au serveur")
            return True
            
        except Exception as e:
            self.log("❌", f"Erreur connexion: {e}")
            return False
            
    def send_message(self, message):
        if not self.connected:
            return False
            
        try:
            self.log("📤", f"Envoi: {message.strip()}")
            self.socket.send(message.encode() + b'\n')
            return True
        except Exception as e:
            self.log("❌", f"Erreur envoi: {e}")
            return False
            
    def receive_message(self, timeout=65):
        if not self.connected:
            return None
            
        try:
            self.socket.settimeout(timeout)
            data = self.socket.recv(1024)
            if not data:
                self.log("🔌", "Connexion fermée")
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
            
    def test_timeout_protocol(self):
        """Test du timeout de 60 secondes"""
        self.log("🧪", "=== TEST TIMEOUT PROTOCOLE ===")
        
        # Initialiser
        if not self.send_message("0"):
            return False
            
        response = self.receive_message(10)
        if not response:
            self.log("❌", "Pas de réponse à l'initialisation")
            return False
            
        # Attendre 65 secondes pour déclencher timeout serveur
        self.log("⏰", "Attente de 65s pour déclencher timeout serveur...")
        response = self.receive_message(70)
        
        if response and response == "4":
            self.log("✅", "Timeout serveur reçu correctement (code 4)")
            return True
        else:
            self.log("❌", f"Timeout serveur attendu mais reçu: {response}")
            return False
            
    def test_error_counting(self):
        """Test comptage d'erreurs avec abandon après 2 erreurs"""
        self.log("🧪", "=== TEST COMPTAGE ERREURS ===")
        
        # Initialiser
        if not self.send_message("0"):
            return False
            
        response = self.receive_message(10)
        if not response:
            return False
            
        # Envoyer 2 messages malformés
        self.log("🔥", "Envoi première erreur malformée...")
        if not self.send_message("INVALID_MESSAGE"):
            return False
            
        response = self.receive_message(5)
        if response != "-5":
            self.log("❌", f"Attendu -5, reçu: {response}")
            return False
        self.log("✅", "Première erreur -5 reçue")
            
        self.log("🔥", "Envoi deuxième erreur malformée...")
        if not self.send_message("ANOTHER_INVALID"):
            return False
            
        response = self.receive_message(5)
        if response == "-7":
            self.log("✅", "Abandon automatique après 2 erreurs (code -7)")
            return True
        else:
            self.log("❌", f"Attendu abandon -7, reçu: {response}")
            return False
            
    def test_move_recovery(self):
        """Test récupération de coup perdu"""
        self.log("🧪", "=== TEST RÉCUPÉRATION COUP ===")
        
        # Initialiser
        if not self.send_message("0"):
            return False
            
        response = self.receive_message(10)
        if not response:
            return False
            
        # Jouer un coup valide
        self.log("🎯", "Envoi coup valide...")
        if not self.send_message("1|D3|W"):
            return False
            
        response = self.receive_message(5)
        if not response or not response.startswith("1|"):
            self.log("❌", f"Coup pas accepté: {response}")
            return False
        self.log("✅", "Coup accepté")
            
        # Demander récupération
        self.log("🔄", "Demande récupération coup...")
        if not self.send_message("-6"):
            return False
            
        response = self.receive_message(5)
        if response and response.startswith("-6|"):
            self.log("✅", f"Récupération reçue: {response}")
            return True
        else:
            self.log("❌", f"Récupération attendue, reçu: {response}")
            return False
            
    def test_normal_with_timeouts(self):
        """Test normal avec timeouts activés"""
        self.log("🧪", "=== TEST NORMAL AVEC TIMEOUTS ===")
        
        # Initialiser
        if not self.send_message("0"):
            return False
            
        response = self.receive_message(10)
        if not response:
            return False
        self.log("✅", "Jeu initialisé")
            
        # Jouer quelques coups valides
        moves = ["1|D3|W", "1|E6|W", "1|F5|W"]
        
        for move in moves:
            self.log("🎯", f"Coup: {move}")
            if not self.send_message(move):
                return False
                
            response = self.receive_message(5)
            if response:
                self.log("📨", f"Réponse: {response}")
            
            time.sleep(2)  # Pause entre coups
            
        self.log("✅", "Test normal terminé avec succès")
        return True
        
    def run_test(self):
        if not self.connect():
            return False
            
        try:
            if self.test_type == 'timeout':
                return self.test_timeout_protocol()
            elif self.test_type == 'errors':
                return self.test_error_counting()
            elif self.test_type == 'recovery':
                return self.test_move_recovery()
            elif self.test_type == 'normal':
                return self.test_normal_with_timeouts()
            else:
                self.log("❌", f"Type de test inconnu: {self.test_type}")
                return False
                
        finally:
            if self.socket:
                self.socket.close()
                
def main():
    host = sys.argv[1] if len(sys.argv) > 1 else '192.168.1.171'
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 4321
    test_type = sys.argv[3] if len(sys.argv) > 3 else 'normal'
    
    print(f"🎮 Test Protocole Amélioré - {test_type.upper()}")
    print(f"📡 Serveur: {host}:{port}")
    print("=" * 50)
    
    tester = EnhancedProtocolTester(host, port, test_type)
    success = tester.run_test()
    
    print("=" * 50)
    if success:
        print("✅ Test réussi!")
    else:
        print("❌ Test échoué!")
        
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main()) 
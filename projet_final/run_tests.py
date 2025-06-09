#!/usr/bin/env python3
"""
🎯 Lanceur de Tests Othello - Compatibilité Protocole
===================================================

Script principal pour tester facilement la compatibilité
de votre implémentation avec le protocole standard.

Usage:
    python run_tests.py
"""

import sys
import subprocess
import time
import os

def print_header():
    """Afficher l'en-tête"""
    print("🎮 TESTS DE COMPATIBILITÉ OTHELLO")
    print("=" * 60)
    print()
    print("🎯 OBJECTIF: Valider que votre serveur Python respecte")
    print("   le protocole et peut communiquer avec des clients externes")
    print()

def print_menu():
    """Afficher le menu"""
    print("📋 TESTS DISPONIBLES:")
    print()
    print("1️⃣  TEST NORMAL       - Client IA vs votre serveur Python")
    print("2️⃣  TEST ERREURS      - Client envoie coups invalides")
    print("3️⃣  TEST TIMEOUT      - Client simule des timeouts")
    print("4️⃣  SERVEUR TEST      - Serveur Python avec IA autonome")
    print("5️⃣  CLIENT MANUEL     - Mode interactif pour tests manuels")
    print("6️⃣  AIDE             - Instructions détaillées")
    print("0️⃣  QUITTER")
    print()

def check_server_running(host='192.168.1.115', port=4321):
    """Vérifier si le serveur tourne"""
    import socket
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except:
        return False

def run_test_client(mode=0):
    """Lancer le client de test"""
    print(f"🚀 Lancement du client de test (mode {mode})...")
    print("-" * 50)
    
    # Vérifier que le serveur tourne
    if not check_server_running():
        print("❌ ERREUR: Serveur non accessible sur 192.168.1.171:4321")
        print()
        print("💡 SOLUTION:")
        print("   1. Ouvrez un nouveau terminal")
        print("   2. Lancez: python app.py")
        print("   3. Attendez: 'TCP server started on...'")
        print("   4. Relancez ce test")
        return False
    
    try:
        cmd = [sys.executable, "test_client.py", "192.168.1.115", "4321", str(mode)]
        result = subprocess.run(cmd, check=False)
        return result.returncode == 0
    except FileNotFoundError:
        print("❌ Erreur: test_client.py non trouvé")
        return False
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return False

def run_manual_client():
    """Lancer le client manuel"""
    print("📝 Lancement du client manuel...")
    print("-" * 50)
    print("🎯 Mode interactif - Vous tapez les messages")
    print("📋 Commandes: 0, 1|move|player, 3, 4, help, quit")
    print("💡 Le serveur doit tourner sur 192.168.1.171:4321")
    print("⏹️  Tapez 'quit' pour sortir du mode manuel")
    print("-" * 50)
    
    try:
        cmd = [sys.executable, "test_manual.py", "192.168.1.115", "4321"]
        subprocess.run(cmd, check=False)
        return True
    except FileNotFoundError:
        print("❌ Erreur: test_manual.py non trouvé")
        return False
    except KeyboardInterrupt:
        print("\n🛑 Client manuel arrêté")
        return True
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return False

def run_test_server():
    """Lancer le serveur de test"""
    print("🏁 Lancement du serveur de test...")
    print("-" * 50)
    print("📍 Serveur démarré sur localhost:4322")
    print("🤖 P1 (Black) joué automatiquement par l'IA")
    print("👤 P2 (White) attendant connexion client")
    print()
    print("💡 Dans un autre terminal, vous pouvez:")
    print("   python test_client.py 192.168.1.171 4322 0")
    print()
    print("⏹️  Appuyez sur Ctrl+C pour arrêter")
    print("-" * 50)
    
    try:
        cmd = [sys.executable, "test_server.py", "4322"]
        subprocess.run(cmd, check=False)
        return True
    except FileNotFoundError:
        print("❌ Erreur: test_server.py non trouvé")
        return False
    except KeyboardInterrupt:
        print("\n🛑 Serveur arrêté")
        return True
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return False

def show_help():
    """Afficher l'aide détaillée"""
    print("📖 AIDE DÉTAILLÉE")
    print("=" * 60)
    print()
    print("🎯 PROTOCOLE TESTÉ:")
    print()
    print("📤 Messages Client → Serveur:")
    print("   0              - Initialiser le jeu")
    print("   1|move|player  - Jouer un coup (ex: 1|D3|W)")
    print("   3              - Abandonner")
    print("   4              - Déclarer timeout")
    print()
    print("📥 Messages Serveur → Client:")
    print("   -1             - OK (jeu initialisé)")
    print("   1|move|player  - Coup joué (ex: 1|E4|B)")
    print("   2|winner       - Fin de jeu (ex: 2|B, 2|W, 2|NONE)")
    print("   -3             - Coup illégal")
    print("   -2             - Erreur serveur")
    print("   -5             - Message mal compris")
    print()
    print("🧪 DESCRIPTION DES TESTS:")
    print()
    print("1️⃣  TEST NORMAL:")
    print("   • Client se connecte à votre serveur Python")
    print("   • Joue une partie complète avec IA random")
    print("   • Vérifie l'échange de messages")
    print()
    print("2️⃣  TEST ERREURS:")
    print("   • Envoie délibérément des coups invalides")
    print("   • Teste la récupération d'erreur")
    print("   • Vérifie les codes d'erreur (-3)")
    print()
    print("3️⃣  TEST TIMEOUT:")
    print("   • Simule un client qui ne répond plus")
    print("   • Teste la gestion des timeouts")
    print("   • Vérifie la robustesse du serveur")
    print()
    print("4️⃣  SERVEUR TEST:")
    print("   • Serveur Python de référence avec IA")
    print("   • Permet de tester votre client Python")
    print("   • Comparaison avec implémentation standard")
    print()
    print("✅ CRITÈRES DE SUCCÈS:")
    print("   • Connexion établie sans erreur")
    print("   • Initialisation (0 → -1)")
    print("   • Échange de coups corrects")
    print("   • Gestion d'erreurs appropriée")
    print("   • Fin de jeu propre (2|winner)")
    print()

def main():
    """Boucle principale"""
    print_header()
    
    while True:
        print_menu()
        
        try:
            choice = input("👉 Votre choix (0-6): ").strip()
        except KeyboardInterrupt:
            print("\n👋 Au revoir!")
            break
        except EOFError:
            break
            
        print()
        
        if choice == '1':
            print("🚀 TEST NORMAL")
            print("=" * 30)
            success = run_test_client(0)
            if success:
                print("\n✅ Test normal réussi!")
            else:
                print("\n❌ Test normal échoué")
                
        elif choice == '2':
            print("🧪 TEST ERREURS")
            print("=" * 30)
            success = run_test_client(1)
            if success:
                print("\n✅ Test erreurs réussi!")
            else:
                print("\n❌ Test erreurs échoué")
                
        elif choice == '3':
            print("⏰ TEST TIMEOUT")
            print("=" * 30)
            success = run_test_client(2)
            if success:
                print("\n✅ Test timeout réussi!")
            else:
                print("\n❌ Test timeout échoué")
                
        elif choice == '4':
            print("🏁 SERVEUR TEST")
            print("=" * 30)
            run_test_server()
            
        elif choice == '5':
            print("📝 CLIENT MANUEL")
            print("=" * 30)
            run_manual_client()
            
        elif choice == '6':
            show_help()
            
        elif choice == '0':
            print("👋 Au revoir!")
            break
            
        else:
            print("❌ Choix invalide. Veuillez sélectionner 0-6.")
            
        print("\n" + "="*60 + "\n")
        input("Appuyez sur Entrée pour continuer...")
        print()


if __name__ == "__main__":
    main() 
#!/usr/bin/env python3
"""
Script de test pour la reconnaissance vocale hors ligne
"""

def test_voice_simple():
    """Test simple de la reconnaissance vocale"""
    print("=" * 50)
    print("🎤 TEST DE RECONNAISSANCE VOCALE HORS LIGNE")
    print("=" * 50)
    
    try:
        from src.audio import test_microphone, obtenir_coordonnees
        
        # Test 1: Microphone
        print("\n📋 Test 1: Vérification du microphone")
        if test_microphone():
            print("✅ Microphone fonctionne !")
        else:
            print("❌ Problème avec le microphone")
            return
        
        # Test 2: Reconnaissance simple
        print("\n📋 Test 2: Reconnaissance de coordonnées")
        print("🗣️  Quand ça commence, dites clairement une coordonnée comme 'C3' ou 'E5'")
        input("Appuyez sur Entrée pour commencer le test...")
        
        coords = obtenir_coordonnees()
        if coords:
            row, col = coords
            notation = chr(ord('A') + col) + str(row + 1)
            print(f"🎯 SUCCÈS ! Coordonnée détectée: {notation}")
        else:
            print("❌ Aucune coordonnée détectée")
            
        # Test 3: Test multiple
        print("\n📋 Test 3: Test de plusieurs essais")
        for i in range(3):
            print(f"\n🎤 Essai {i+1}/3")
            print("🗣️  Dites une autre coordonnée...")
            input("Appuyez sur Entrée...")
            
            coords = obtenir_coordonnees()
            if coords:
                row, col = coords
                notation = chr(ord('A') + col) + str(row + 1)
                print(f"✅ Essai {i+1}: {notation}")
            else:
                print(f"❌ Essai {i+1}: Échec")
        
        print("\n🎉 Tests terminés !")
        
    except ImportError as e:
        print(f"❌ Erreur d'import: {e}")
        print("💡 Assurez-vous que pyaudio et numpy sont installés:")
        print("   pip install pyaudio numpy")
    except Exception as e:
        print(f"❌ Erreur: {e}")

if __name__ == "__main__":
    test_voice_simple() 
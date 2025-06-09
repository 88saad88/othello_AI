#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Script de diagnostic audio pour Raspberry Pi
"""

import sys
import os
import subprocess

print("🔍 DIAGNOSTIC AUDIO RASPBERRY PI")
print("=" * 40)

# 1. Test des imports
print("\n1️⃣ TEST DES IMPORTS")
print("-" * 20)

try:
    import pyaudio
    print("✅ PyAudio importé")
except ImportError as e:
    print(f"❌ PyAudio ERROR: {e}")

try:
    import vosk
    print("✅ Vosk importé")
    print(f"   Version: {getattr(vosk, '__version__', 'unknown')}")
except ImportError as e:
    print(f"❌ Vosk ERROR: {e}")

try:
    import sounddevice
    print("✅ SoundDevice importé")
except ImportError as e:
    print(f"❌ SoundDevice ERROR: {e}")

# 2. Test du modèle Vosk
print("\n2️⃣ TEST DU MODÈLE VOSK")
print("-" * 25)

model_path = "vosk-model-small-en-us-0.15"
if os.path.exists(model_path):
    print(f"✅ Dossier modèle trouvé: {model_path}")
    
    # Vérifier les fichiers essentiels
    essential_files = ["am", "graph", "ivector", "conf"]
    for file in essential_files:
        file_path = os.path.join(model_path, file)
        if os.path.exists(file_path):
            print(f"✅ {file}/ présent")
        else:
            print(f"❌ {file}/ MANQUANT")
else:
    print(f"❌ Modèle manquant: {model_path}")
    print("💡 Téléchargez avec: wget https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip")

# 3. Test du chargement Vosk
print("\n3️⃣ TEST DU CHARGEMENT VOSK")
print("-" * 30)

try:
    import vosk
    if os.path.exists(model_path):
        print("🧠 Tentative de chargement du modèle...")
        model = vosk.Model(model_path)
        recognizer = vosk.KaldiRecognizer(model, 16000)
        print("✅ Modèle Vosk chargé avec succès!")
    else:
        print("❌ Modèle non trouvé, impossible de tester")
except Exception as e:
    print(f"❌ Erreur chargement Vosk: {e}")

# 4. Test des périphériques audio
print("\n4️⃣ TEST DES PÉRIPHÉRIQUES AUDIO")
print("-" * 35)

try:
    # Lister les périphériques d'entrée
    result = subprocess.run(['arecord', '-l'], capture_output=True, text=True)
    if result.returncode == 0:
        print("🎤 Périphériques d'enregistrement:")
        print(result.stdout)
    else:
        print("❌ Impossible de lister les périphériques")
except Exception as e:
    print(f"❌ Erreur périphériques: {e}")

# 5. Test PyAudio
print("\n5️⃣ TEST PYAUDIO")
print("-" * 15)

try:
    import pyaudio
    audio = pyaudio.PyAudio()
    
    print(f"📊 Périphériques PyAudio: {audio.get_device_count()}")
    
    # Chercher un périphérique d'entrée
    input_device = None
    for i in range(audio.get_device_count()):
        device_info = audio.get_device_info_by_index(i)
        if device_info['maxInputChannels'] > 0:
            print(f"🎤 Device {i}: {device_info['name']} (inputs: {device_info['maxInputChannels']})")
            if input_device is None:
                input_device = i
    
    if input_device is not None:
        print(f"✅ Périphérique d'entrée trouvé: {input_device}")
    else:
        print("❌ Aucun périphérique d'entrée trouvé")
    
    audio.terminate()
    
except Exception as e:
    print(f"❌ Erreur PyAudio: {e}")

# 6. Test du module audio du projet
print("\n6️⃣ TEST DU MODULE AUDIO DU PROJET")
print("-" * 40)

try:
    sys.path.append('src')
    from audio import VoskVoiceRecognizer
    
    recognizer = VoskVoiceRecognizer()
    
    if recognizer.model:
        print("✅ VoskVoiceRecognizer initialisé avec succès")
    else:
        print("❌ VoskVoiceRecognizer: modèle non chargé")
        
except Exception as e:
    print(f"❌ Erreur module audio: {e}")

# 7. Test des permissions
print("\n7️⃣ TEST DES PERMISSIONS")
print("-" * 25)

# Vérifier les groupes de l'utilisateur
try:
    result = subprocess.run(['groups'], capture_output=True, text=True)
    groups = result.stdout.strip()
    print(f"👤 Groupes utilisateur: {groups}")
    
    if 'audio' in groups:
        print("✅ Utilisateur dans le groupe 'audio'")
    else:
        print("❌ Utilisateur PAS dans le groupe 'audio'")
        print("💡 Ajoutez avec: sudo usermod -a -G audio $USER")
        
except Exception as e:
    print(f"❌ Erreur permissions: {e}")

print("\n🎯 RÉSUMÉ ET SOLUTIONS")
print("=" * 25)
print("Si problèmes détectés:")
print("• Modèle manquant → wget + unzip")
print("• Permissions → sudo usermod -a -G audio $USER")
print("• PyAudio → sudo apt install python3-pyaudio")
print("• Vosk → pip3 install vosk --break-system-packages")
print("\n🔄 Redémarrez après changement de groupes!") 
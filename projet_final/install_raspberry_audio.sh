#!/bin/bash
# Installation complète audio pour Raspberry Pi
# Pour projet Othello avec reconnaissance vocale

echo "🍓 INSTALLATION AUDIO RASPBERRY PI"
echo "=================================="

# Mise à jour système
echo "📦 Mise à jour du système..."
sudo apt update && sudo apt upgrade -y

# Installation dépendances système
echo "🔧 Installation des dépendances système..."
sudo apt install -y \
    portaudio19-dev \
    python3-pyaudio \
    python3-dev \
    python3-pip \
    build-essential \
    alsa-utils \
    pulseaudio \
    unzip \
    wget

# Installation PyAudio via apt (plus stable sur Raspberry Pi)
echo "🎤 Installation PyAudio..."
sudo apt install -y python3-pyaudio

# Installation Vosk et dépendances Python
echo "🗣️ Installation Vosk..."
pip3 install vosk==0.3.45 sounddevice numpy

# Téléchargement modèle Vosk
echo "📥 Téléchargement du modèle Vosk (40MB)..."
if [ ! -f "vosk-model-small-en-us-0.15.zip" ]; then
    wget https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
    echo "✅ Modèle téléchargé"
else
    echo "ℹ️ Modèle déjà téléchargé"
fi

# Extraction du modèle
echo "📂 Extraction du modèle..."
if [ ! -d "vosk-model-small-en-us-0.15" ]; then
    unzip vosk-model-small-en-us-0.15.zip
    echo "✅ Modèle extrait"
else
    echo "ℹ️ Modèle déjà extrait"
fi

# Test installation
echo "🧪 Test de l'installation..."
python3 -c "
try:
    import pyaudio
    print('✅ PyAudio OK')
except ImportError as e:
    print(f'❌ PyAudio ERROR: {e}')

try:
    import vosk
    print('✅ Vosk OK') 
except ImportError as e:
    print(f'❌ Vosk ERROR: {e}')

try:
    import sounddevice
    print('✅ SoundDevice OK')
except ImportError as e:
    print(f'❌ SoundDevice ERROR: {e}')

import os
if os.path.exists('vosk-model-small-en-us-0.15'):
    print('✅ Modèle Vosk présent')
else:
    print('❌ Modèle Vosk manquant')
"

echo ""
echo "🎯 CONFIGURATION AUDIO RASPBERRY PI"
echo "===================================="

# Configuration audio
echo "🔊 Configuration des périphériques audio..."
echo "Périphériques audio disponibles:"
arecord -l

echo ""
echo "🎤 Pour tester le microphone:"
echo "arecord -d 3 test.wav && aplay test.wav"

echo ""
echo "🚀 INSTALLATION TERMINÉE!"
echo "========================"
echo "✅ PyAudio installé"
echo "✅ Vosk installé"
echo "✅ Modèle téléchargé"
echo ""
echo "🎮 Pour tester dans votre projet Othello:"
echo "python3 src/app.py" 
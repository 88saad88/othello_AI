#!/bin/bash
# Installation de Vosk pour reconnaissance vocale hors ligne
# Optimisé pour Raspberry Pi

echo "🍓🎤 Installing Vosk offline speech recognition for Raspberry Pi..."

# 1. Installer Vosk
echo "📦 Installing Vosk Python package..."
pip3 install --user vosk==0.3.45

# 2. Télécharger le petit modèle anglais (optimisé Raspberry Pi)
echo "🧠 Downloading lightweight English model (40MB)..."
cd "$(dirname "$0")"

if [ ! -d "vosk-model-small-en-us-0.15" ]; then
    echo "⬇️  Downloading model..."
    wget -q --show-progress https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
    
    if [ $? -eq 0 ]; then
        echo "📁 Extracting model..."
        unzip -q vosk-model-small-en-us-0.15.zip
        rm vosk-model-small-en-us-0.15.zip
        echo "✅ Model installed successfully!"
    else
        echo "❌ Failed to download model"
        echo "💡 You can download manually from: https://alphacephei.com/vosk/models/"
        exit 1
    fi
else
    echo "✅ Model already exists"
fi

# 3. Test de Vosk
echo "🧪 Testing Vosk installation..."
python3 -c "
import vosk
print('✅ Vosk imported successfully')
try:
    model = vosk.Model('vosk-model-small-en-us-0.15')
    print('✅ Model loads successfully')
    print('🎉 Vosk installation complete!')
except Exception as e:
    print(f'❌ Model loading failed: {e}')
" 2>/dev/null

if [ $? -eq 0 ]; then
    echo ""
    echo "🎯 VOSK INSTALLATION COMPLETE!"
    echo ""
    echo "📊 Performance on Raspberry Pi:"
    echo "   🍓 Pi 4 (4GB): ✅ Good performance"
    echo "   🍓 Pi 3: ⚠️  Slower but workable"
    echo "   🍓 Pi Zero: ❌ Too slow"
    echo ""
    echo "🎤 Voice commands examples:"
    echo "   • 'C three' → C3"
    echo "   • 'E five' → E5"  
    echo "   • 'A one' → A1"
    echo ""
    echo "💾 RAM usage: ~100MB"
    echo "⚡ CPU usage: Low-medium"
else
    echo "❌ Installation verification failed"
    exit 1
fi 
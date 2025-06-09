#!/bin/bash
# Installation du modèle français pour Vosk
# Pour dire "C trois", "E cinq", etc.

echo "🇫🇷 Installing French model for Vosk..."

cd "$(dirname "$0")"

if [ ! -d "vosk-model-small-fr-0.22" ]; then
    echo "⬇️  Downloading French model (39MB)..."
    wget -q --show-progress https://alphacephei.com/vosk/models/vosk-model-small-fr-0.22.zip
    
    if [ $? -eq 0 ]; then
        echo "📁 Extracting French model..."
        unzip -q vosk-model-small-fr-0.22.zip
        rm vosk-model-small-fr-0.22.zip
        echo "✅ French model installed!"
    else
        echo "❌ Failed to download French model"
        exit 1
    fi
else
    echo "✅ French model already exists"
fi

# Test du modèle français
echo "🧪 Testing French model..."
python3 -c "
import vosk
try:
    model = vosk.Model('vosk-model-small-fr-0.22')
    print('✅ French model loads successfully')
    print('🎉 Ready for French voice commands!')
except Exception as e:
    print(f'❌ French model loading failed: {e}')
" 2>/dev/null

echo ""
echo "🇫🇷 FRANÇAIS READY!"
echo ""
echo "🎤 Commandes vocales françaises:"
echo "   • 'C trois' → C3"
echo "   • 'E cinq' → E5"  
echo "   • 'A un' → A1"
echo "   • 'H huit' → H8"
echo ""
echo "🔧 Pour utiliser le français:"
echo "   Changez la langue dans l'interface web" 
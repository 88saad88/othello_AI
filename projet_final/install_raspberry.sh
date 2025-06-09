#!/bin/bash
# Installation script for Othello Game on Raspberry Pi
# Optimized for low resource consumption

echo "🍓 Installing Othello Game for Raspberry Pi..."

# Update system
echo "📦 Updating system packages..."
sudo apt update

# Install system dependencies for audio
echo "🎤 Installing audio system dependencies..."
sudo apt install -y portaudio19-dev python3-dev python3-pip alsa-utils

# Install Python dependencies
echo "🐍 Installing Python dependencies..."
pip3 install --user flask==3.0.0
pip3 install --user flask-socketio==5.3.6
pip3 install --user werkzeug==3.0.0
pip3 install --user numpy==1.24.3
pip3 install --user pyaudio==0.2.11

# Set up audio permissions
echo "🔧 Setting up audio permissions..."
sudo usermod -a -G audio $USER

# Create systemd service (optional)
echo "⚙️ Creating systemd service..."
sudo tee /etc/systemd/system/othello.service > /dev/null <<EOF
[Unit]
Description=Othello Game Server
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/othello
ExecStart=/usr/bin/python3 app.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Enable service (commented out by default)
# sudo systemctl enable othello.service

echo "✅ Installation completed!"
echo ""
echo "🎮 To start the game:"
echo "   python3 app.py"
echo ""
echo "🎤 Voice recognition features:"
echo "   - Works OFFLINE (no internet required)"
echo "   - Say coordinates clearly: 'C3', 'E5', etc."
echo "   - Optimized for Raspberry Pi (low CPU usage)"
echo ""
echo "🌐 Access the game at: http://localhost:4322"
echo "📱 Or from other devices: http://[PI_IP]:4322" 
from flask import Flask, render_template, jsonify, request
import json
from audio import obtenir_coordonnees  # Importer la fonction de reconnaissance vocale

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/move', methods=['POST'])
def make_move():
    data = request.json
    # Ici, nous ajouterons la logique pour traiter les mouvements
    return jsonify({'status': 'success'})

@app.route('/api/voice', methods=['POST'])
def voice_recognition():
    try:
        row, col = obtenir_coordonnees()
        return jsonify({'status': 'success', 'row': row, 'col': col})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')
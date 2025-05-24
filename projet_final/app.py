from flask import Flask, render_template, jsonify, request
import json
from audio import obtenir_coordonnees  # Importer la fonction de reconnaissance vocale
from othello_tflite import OthelloTFLiteAI


app = Flask(__name__, template_folder='templates', static_folder='static')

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
    



ai = OthelloTFLiteAI("othello_model.tflite")

@app.route('/api/ia-move', methods=['POST'])
def ia_move():
    data = request.get_json()
    board = np.array(data['board'])
    color = data['color']  # 1 = noir, 2 = blanc

    # One-hot encoding
    one_hot = np.zeros((8, 8, 3))
    one_hot[board == 0, 0] = 1
    one_hot[board == 1, 1] = 1
    one_hot[board == 2, 2] = 1

    policy = ai.predict(one_hot)
    best_move = int(np.argmax(policy))
    row, col = divmod(best_move, 8)

    return jsonify({'row': row, 'col': col})


@app.route("/")
def home():
    return render_template("index.html")  # ton fichier HTML principal

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')
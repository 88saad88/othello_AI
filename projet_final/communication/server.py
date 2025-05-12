import socket
import json

HOST = '0.0.0.0'
PORT = 4321

initial_board = [['.' for _ in range(8)] for _ in range(8)]
initial_board[3][3] = 'W'
initial_board[3][4] = 'B'
initial_board[4][3] = 'B'
initial_board[4][4] = 'W'

def handle_client(conn):
    while True:
        data = conn.recv(4096).decode()
        if not data:
            break

        header, *body = data.strip().split('|')
        header = int(header)

        if header == 0:  # init
            response = f"-1|{json.dumps(initial_board)}"
        elif header == 1:  # jouer un coup
            move, board_json, buffer, player = body
            # Ici tu dois intégrer la logique pour valider le coup etc.
            new_board = json.loads(board_json)  # exemple basique
            response = f"-1|{move}|{json.dumps(new_board)}|{player}"
        elif header == 3:  # abandon
            response = "-1"
        elif header == 4:  # égalité
            response = "-1"
        else:
            response = "-2"  # Erreur non reconnue

        conn.sendall(response.encode())

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.bind((HOST, PORT))
    s.listen(1)
    print(f"Serveur Othello en attente sur le port {PORT}...")
    conn, addr = s.accept()
    with conn:
        print(f"Connecté à {addr}")
        handle_client(conn)

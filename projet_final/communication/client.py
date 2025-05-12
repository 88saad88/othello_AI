import socket
import json

SERVER_IP = '127.0.0.1'  # change to your server’s IP if needed
PORT = 4321

def send_and_receive(sock, message):
    print(f"Sending: {message.strip()}")
    sock.sendall((message + '\n').encode())  # Java expects newline-ended messages
    response = sock.recv(8192).decode().strip()
    print(f"Received: {response}")
    return response

def main():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.connect((SERVER_IP, PORT))

        # ▶ Step 1: Request initial board
        send_and_receive(sock, "0")

        # ▶ Step 2: Send a move
        move = "D3"
        board = [['.' for _ in range(8)] for _ in range(8)]
        board[3][3], board[3][4] = 'W', 'B'
        board[4][3], board[4][4] = 'B', 'W'
        buffer = [('E4','W'), ('E3','B'), ('F3','W')]
        player = 'B'

        board_json = json.dumps(board)
        buffer_json = json.dumps(buffer)

        message = f"1|{move}|{board_json}|{buffer_json}|{player}"
        send_and_receive(sock, message)

        # ▶ Step 3 (optional): Abandon
        # send_and_receive(sock, "3")

if __name__ == "__main__":
    main()

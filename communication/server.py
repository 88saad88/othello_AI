import socket
import threading

HOST = '0.0.0.0'
PORT = 4321
clients = []

def handle_client(conn, addr):
    print(f"[NEW CONNECTION] {addr} connected.")
    try:
        while True:
            data = conn.recv(1024).decode()
            if not data:
                break
            header, body = data.split('|', 1)
            print(f"[MESSAGE] {addr} -> {data}")
            for client_conn in clients:
                if client_conn != conn:
                    client_conn.sendall(data.encode())
    except ConnectionResetError:
        print(f"[DISCONNECTED] {addr} disconnected.")
    finally:
        conn.close()
        clients.remove(conn)

def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((HOST, PORT))
    server.listen(2)
    print(f"[LISTENING] Server is running on {HOST}:{PORT}")

    while len(clients) < 2:
        conn, addr = server.accept()
        clients.append(conn)
        thread = threading.Thread(target=handle_client, args=(conn, addr))
        thread.start()

        if len(clients) == 1:
            conn.sendall("0|b".encode())  # First player is Black
        elif len(clients) == 2:
            conn.sendall("0|w".encode())  # Second player is White
            print("[GAME START] Both players connected. Game starting.")

if __name__ == "__main__":
    start_server()

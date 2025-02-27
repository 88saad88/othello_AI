import socket
import threading

HOST = '0.0.0.0'  # Listen on all interfaces
PORT = 4321
clients = {}  # Store connected clients

def handle_client(conn, addr):
    print(f"[NEW CONNECTION] {addr} connected.")
    
    try:
        while True:
            data = conn.recv(1024).decode()
            if not data:
                break
            
            header, body = data.split('|', 1)
            print(f"[MESSAGE] {addr} -> {data}")

            # Forward message to the other client
            for client_addr, client_conn in clients.items():
                if client_addr != addr:
                    client_conn.sendall(data.encode())
    except ConnectionResetError:
        print(f"[DISCONNECTED] {addr} disconnected.")
    finally:
        conn.close()
        del clients[addr]

def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((HOST, PORT))
    server.listen(2)  # Allow only two players
    print(f"[LISTENING] Server is running on {HOST}:{PORT}")

    while True:
        conn, addr = server.accept()
        if len(clients) < 2:
            clients[addr] = conn
            thread = threading.Thread(target=handle_client, args=(conn, addr))
            thread.start()
        else:
            conn.sendall("SERVER FULL".encode())
            conn.close()

if __name__ == "__main__":
    start_server()

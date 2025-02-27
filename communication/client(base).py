import socket

HOST = '127.0.0.1'  
PORT = 4321

def send_message(sock, header, body):
    message = f"{header}|{body}"
    sock.sendall(message.encode())

def main():
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.connect((HOST, PORT))

    print("[CONNECTED] Connected to the server.")
    
    while True:
        msg = input("Enter command (header|body): ")
        if msg.lower() == "exit":
            break
        
        send_message(client, *msg.split('|', 1))

        response = client.recv(1024).decode()
        if response:
            print(f"[RECEIVED] {response}")

    client.close()

if __name__ == "__main__":
    main()

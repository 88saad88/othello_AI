import socket
import ast  # For safely converting board state from string
import time

HOST = '127.0.0.1'  # Change to server IP if needed
PORT = 4321

BOARD_SIZE = 8
WHITE, BLACK, EMPTY = 'w', 'b', '.'

def initialize_board():
    """ Creates the starting Othello board """
    board = [[EMPTY] * BOARD_SIZE for _ in range(BOARD_SIZE)]
    board[3][3], board[4][4] = WHITE, WHITE
    board[3][4], board[4][3] = BLACK, BLACK
    return board

def print_board(board):
    """ Prints the board to the console """
    print("\n  0 1 2 3 4 5 6 7")
    print("  ----------------")
    for i, row in enumerate(board):
        print(f"{i}|{' '.join(row)}|{i}")
    print("  ----------------")
    print("  0 1 2 3 4 5 6 7\n")

def is_valid_move(board, row, col, player):
    """ Checks if a move is valid """
    if board[row][col] != EMPTY:
        return False
    
    opponent = WHITE if player == BLACK else BLACK
    directions = [(-1, -1), (-1, 0), (-1, 1), (0, -1), 
                  (0, 1), (1, -1), (1, 0), (1, 1)]
    
    for dr, dc in directions:
        r, c = row + dr, col + dc
        found_opponent = False

        while 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE and board[r][c] == opponent:
            found_opponent = True
            r += dr
            c += dc

        if found_opponent and 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE and board[r][c] == player:
            return True  # Valid move found

    return False

def apply_move(board, row, col, player):
    """ Applies a move and flips opponent pieces """
    board[row][col] = player
    opponent = WHITE if player == BLACK else BLACK
    directions = [(-1, -1), (-1, 0), (-1, 1), (0, -1), 
                  (0, 1), (1, -1), (1, 0), (1, 1)]
    
    for dr, dc in directions:
        r, c = row + dr, col + dc
        to_flip = []

        while 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE and board[r][c] == opponent:
            to_flip.append((r, c))
            r += dr
            c += dc

        if to_flip and 0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE and board[r][c] == player:
            for r, c in to_flip:
                board[r][c] = player

def send_message(sock, header, body):
    """ Sends a message to the server """
    message = f"{header}|{body}"
    sock.sendall(message.encode())

def main():
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.connect((HOST, PORT))
    print("[CONNECTED] Connected to the server.")

    board = initialize_board()
    player = None

    while True:
        response = client.recv(1024).decode()
        if not response:
            break

        print(f"[RECEIVED] {response}")
        header, body = response.split('|', 1)

        if header == "0":  # Game start
            board = initialize_board()
            player = 'b'  # First player is black
            print("Game started! You are black (b).")
            print_board(board)

        elif header == "1":  # Move received
            move, board_state, last_player = body.split('|')
            board = ast.literal_eval(board_state)  # Convert board state
            print_board(board)

            if last_player == player:
                print("Waiting for opponent...")
            else:
                while True:
                    move = input("Enter move (row,col) or 'q' to quit: ")
                    if move.lower() == 'q':
                        send_message(client, "3", "resign")
                        return
                    
                    try:
                        row, col = map(int, move.split(","))
                        if is_valid_move(board, row, col, player):
                            apply_move(board, row, col, player)
                            send_message(client, "1", f"{row},{col}|{board}|{player}")
                            break
                        else:
                            print("Invalid move, try again.")
                    except:
                        print("Invalid input, enter row,col (e.g., 2,3).")

        elif header == "2":  # Game over
            winner = body
            print(f"Game over! Winner: {winner}")
            break

    client.close()

if __name__ == "__main__":
    main()

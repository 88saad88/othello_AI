import socket
import threading
import tkinter as tk
from tkinter import messagebox
import ast

# Network Settings
HOST = '127.0.0.1'
PORT = 4321
BOARD_SIZE = 8
WHITE, BLACK, EMPTY = 'w', 'b', '.'


class OthelloGUI:
    def __init__(self, root, client_socket):
        self.root = root
        self.client_socket = client_socket
        self.board = self.initialize_board()
        self.player = None  # Will be assigned after connecting
        self.current_turn = BLACK  # Black starts

        self.root.title("Othello Game")
        self.canvas = tk.Canvas(root, width=400, height=400, bg="green")
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self.handle_click)

        self.status_label = tk.Label(root, text="Waiting for game to start...", font=("Arial", 14))
        self.status_label.pack()

        self.draw_board()
        threading.Thread(target=self.receive_messages, daemon=True).start()

    def initialize_board(self):
        board = [[EMPTY] * BOARD_SIZE for _ in range(BOARD_SIZE)]
        board[3][3], board[4][4] = WHITE, WHITE
        board[3][4], board[4][3] = BLACK, BLACK
        return board

    def draw_board(self):
        self.canvas.delete("all")
        cell_size = 50
        for row in range(BOARD_SIZE):
            for col in range(BOARD_SIZE):
                x0, y0 = col * cell_size, row * cell_size
                x1, y1 = x0 + cell_size, y0 + cell_size
                self.canvas.create_rectangle(x0, y0, x1, y1, outline="black")
                if self.board[row][col] == BLACK:
                    self.canvas.create_oval(x0+5, y0+5, x1-5, y1-5, fill="black")
                elif self.board[row][col] == WHITE:
                    self.canvas.create_oval(x0+5, y0+5, x1-5, y1-5, fill="white")

    def handle_click(self, event):
        if self.player != self.current_turn:
            return  # Ignore clicks if it's not the player's turn

        cell_size = 50
        row, col = event.y // cell_size, event.x // cell_size
        if self.is_valid_move(self.board, row, col, self.player):
            self.apply_move(self.board, row, col, self.player)
            self.send_message(f"1|{row},{col}|{self.board}|{self.player}")
            self.current_turn = WHITE if self.player == BLACK else BLACK
            self.draw_board()

    def send_message(self, message):
        self.client_socket.sendall(message.encode())

    def receive_messages(self):
        while True:
            try:
                response = self.client_socket.recv(1024).decode()
                if not response:
                    break

                header, body = response.split('|', 1)
                if header == "0":  # Game start
                    self.board = self.initialize_board()
                    self.player = body.strip()  # Assign player color ('b' or 'w')
                    self.current_turn = BLACK  # Black always starts
                    color_name = "Black" if self.player == 'b' else "White"
                    self.status_label.config(text=f"Game started! You are {color_name}.")
                    self.draw_board()
                elif header == "1":  # Move received
                    parts = body.split('|')
                    if len(parts) == 3:
                        move, board_state, last_player = parts
                        self.board = ast.literal_eval(board_state)
                        self.current_turn = WHITE if last_player == BLACK else BLACK
                        self.draw_board()
                elif header == "2":  # Game over
                    winner = body.strip()
                    messagebox.showinfo("Game Over", f"Winner: {winner}")
                    self.root.quit()
            except Exception as e:
                print(f"[ERROR] {e}")
                break

    def is_valid_move(self, board, row, col, player):
        if board[row][col] != EMPTY:
            return False
        opponent = WHITE if player == BLACK else BLACK
        directions = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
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

    def apply_move(self, board, row, col, player):
        board[row][col] = player
        opponent = WHITE if player == BLACK else BLACK
        directions = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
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


# Run Client
client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client.connect((HOST, PORT))
print("[CONNECTED] Connected to the server.")

root = tk.Tk()
game = OthelloGUI(root, client)
root.mainloop()
client.close()

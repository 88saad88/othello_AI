import tkinter as tk
from game import Othello
from audio import obtenir_coordonnees

class OthelloGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Othello")
        self.game = Othello()
        self.create_widgets()
        self.update_board()

    def create_widgets(self):
        self.canvas = tk.Canvas(self.root, width=450, height=450)
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self.click_handler)

        self.status_label = tk.Label(self.root, text="Current player: B")
        self.status_label.pack()

        self.voice_button = tk.Button(self.root, text="Voice Command", command=self.voice_command)
        self.voice_button.pack()

        self.quit_button = tk.Button(self.root, text="Quitter le jeu", command=self.root.quit)
        self.quit_button.pack()

    def check_game_over(self):
        if self.game.is_game_over() or not self.game.has_valid_move():
            # Vérifie si l'autre joueur peut jouer
            current_player = self.game.current_player
            self.game.current_player = 'W' if current_player == 'B' else 'B'
            if not self.game.has_valid_move():
                self.game.current_player = current_player
                black = sum(row.count('B') for row in self.game.board)
                white = sum(row.count('W') for row in self.game.board)
                result = f"Game Over!\nFinal Score - Black: {black} White: {white}\n"
                if black > white:
                    result += "Black wins!"
                elif white > black:
                    result += "White wins!"
                else:
                    result += "It's a tie!"
                self.status_label.config(text=result)
                return True
            self.game.current_player = current_player
        return False

    def update_board(self):
        self.canvas.delete("all")
        for i in range(8):
            for j in range(8):
                x0, y0 = j * 50 + 50, i * 50 + 50
                x1, y1 = x0 + 50, y0 + 50
                self.canvas.create_rectangle(x0, y0, x1, y1, fill="green")
                if self.game.board[i][j] == 'B':
                    self.canvas.create_oval(x0, y0, x1, y1, fill="black")
                elif self.game.board[i][j] == 'W':
                    self.canvas.create_oval(x0, y0, x1, y1, fill="white")
        
        for i in range(8):
            self.canvas.create_text(25, i * 50 + 75, text=chr(65 + i), fill="black")
            self.canvas.create_text(i * 50 + 75, 25, text=str(i), fill="black")

    def click_handler(self, event):
        if not self.check_game_over():
            row, col = (event.y - 50) // 50, (event.x - 50) // 50
            if 0 <= row < 8 and 0 <= col < 8:
                if self.game.current_player == 'B' and self.game.make_move(row, col):
                    self.game.current_player = 'W'
                    self.update_board()
                    self.status_label.config(text="Current player: W")
                    if not self.check_game_over():
                        self.root.after(1000, self.ai_move)

    def ai_move(self):
        if not self.check_game_over():
            if self.game.ai_move():
                self.game.current_player = 'B'
                self.update_board()
                self.status_label.config(text="Current player: B")
            else:
                print("AI has no valid moves")

    def voice_command(self):
        row, col = obtenir_coordonnees()
        if self.game.current_player == 'B' and self.game.make_move(row, col):
            self.game.current_player = 'W'
            self.update_board()
            self.status_label.config(text="Current player: W")
            self.root.after(1000, self.ai_move)

if __name__ == "__main__":
    root = tk.Tk()
    app = OthelloGUI(root)
    root.mainloop()
from game import Othello
from audio import obtenir_coordonnees
from gui import OthelloGUI
import tkinter as tk

def jouer_othello():
    game = Othello()
    while True:
        game.print_board()
        if not game.has_valid_move():
            opponent = 'W' if game.current_player == 'B' else 'B'
            if not game.has_valid_move():
                print("Game Over!")
                game.count_score()
                break
            print(f"No valid moves for {game.current_player}. Passing to {opponent}")
            game.current_player = opponent
            continue

        if game.current_player == 'B':
            print(f"Current player: {game.current_player}")
            row, col = obtenir_coordonnees()
            if game.make_move(row, col):
                game.current_player = 'W'
            else:
                print("Invalid move, try again!")
        else:
            game.ai_move()
            game.current_player = 'B'

if __name__ == "__main__":
    root = tk.Tk()
    app = OthelloGUI(root)
    root.mainloop()
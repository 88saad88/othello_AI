#!/usr/bin/env python
""" player.py Humberto Henrique Campos Pinheiro 
Human and Computer classes
"""

from evaluator import Evaluator
from config import WHITE, BLACK
from minimax import Minimax
import random


def change_color(color):
    if color == BLACK:
        return WHITE
    else:
        return BLACK


class Human:

    """ Human player """

    def __init__(self, gui, color="black"):
        self.color = color
        self.gui = gui

    def get_move(self):
        """ Uses gui to handle mouse
        """
        validMoves = self.current_board.get_valid_moves(self.color)
        while True:
            try:
                move_input = input("Entrez votre coup (ex: 3 A) : ")
                if move_input[2]=="A":
                    move_input[2]=1
                if move_input[2]=="B":
                    move_input[2]=2
                if move_input[2]=="C":
                    move_input[2]=3
                if move_input[2]=="D":
                    move_input[2]=4
                if move_input[2]=="E":
                    move_input[2]=5
                if move_input[2]=="F":
                    move_input[2]=6
                if move_input[2]=="G":
                    move_input[2]=7
                if move_input[2]=="H":
                    move_input[2]=8
                move = tuple(map(int, move_input.split()))  # Convertit l'entrée en tuple (ligne, colonne)

                if move in validMoves:
                    break
                else:
                    print("Coup invalide, essayez encore.")

            except ValueError:
                print("Format incorrect. Entrez deux nombres séparés par un espace.")

        self.current_board.apply_move(move, self.color)
        return 0, self.current_board

    
    
    
    def get_current_board(self, board):
        self.current_board = board


class Computer(object):

    def __init__(self, color, prune=3):
        self.depthLimit = prune
        evaluator = Evaluator()
        self.minimaxObj = Minimax(evaluator.score)
        self.color = color

    def get_current_board(self, board):
        self.current_board = board

    def get_move(self):
        return self.minimaxObj.minimax(self.current_board, None, self.depthLimit, self.color,
                                       change_color(self.color))


class RandomPlayer (Computer):

    def get_move(self):
        x = random.sample(self.current_board.get_valid_moves(self.color), 1)
        return x[0]

"""
Module de reconnaissance vocale pour le jeu Othello
"""
import speech_recognition as sr
from word2number import w2n

def transcrire_parole():
    """Capture la parole et la transcrit en texte"""
    recognizer = sr.Recognizer()
    
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source)  # Ajuster au bruit ambiant
        print("Speak now...")
        
        try:
            print("Listening...")
            audio = recognizer.listen(source)  # Capturer l'audio
            
            texte = recognizer.recognize_google(audio, language="en-US")  # Reconnaissance en anglais
            print("You said:", texte)
            return texte
        except sr.UnknownValueError:
            print("I didn't understand.")
        except sr.RequestError:
            print("Connection error with the speech recognition service.")
    
    return None

def obtenir_coordonnees():
    """Obtient les coordonnées de jeu à partir de la commande vocale"""
    while True:
        texte = transcrire_parole()
        if not texte:
            continue
        
        try:
            print(f"Recognized text: {texte}")  # Message de débogage
            
            if texte.lower().startswith("play"):
                parts = texte.split()
                
                if len(parts) == 3:
                    row = parts[1].upper()
                    col = parts[2]
                elif len(parts) == 2:
                    row = parts[1][0].upper()
                    col = parts[1][1:]
                else:
                    print("Incorrect format, try again.")
                    continue
                
                # Convertir la colonne en nombre
                try:
                    col = w2n.word_to_num(col)
                except ValueError:
                    print("Couldn't convert column to number.")
                    continue
                
                # Convertir la ligne en nombre (A=0, B=1, etc.)
                row = ord(row) - 65
                
                if 0 <= row < 8 and 0 <= col < 8:
                    print(f"Parsed coordinates: row={row}, col={col}")
                    return row, col
                else:
                    print("Coordinates out of bounds, try again.")
            else:
                print("Incorrect format, try again.")
        except ValueError:
            print("Incorrect format, try again.")
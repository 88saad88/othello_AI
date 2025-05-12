"""
Module de reconnaissance vocale pour le jeu Othello
"""
import speech_recognition as sr
from word2number import w2n

def transcrire_parole(langue="en-US", timeout=10):
    """Capture la parole et la transcrit en texte"""
    recognizer = sr.Recognizer()
    
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source)  # Ajuster au bruit ambiant
        print("Speak now...")
        
        try:
            print("Listening...")
            audio = recognizer.listen(source, timeout=timeout)  # Capturer l'audio avec un délai maximum
            
            texte = recognizer.recognize_google(audio, language=langue)  # Reconnaissance dans la langue spécifiée
            print("You said:", texte)
            return texte
        except sr.UnknownValueError:
            print("I didn't understand. Please try again.")
        except sr.RequestError:
            print("Connection error with the speech recognition service.")
        except sr.WaitTimeoutError:
            print("Listening timed out. Please try again.")
    
    return None

def obtenir_coordonnees(langue="en-US"):
    """Obtient les coordonnées de jeu à partir de la commande vocale"""
    while True:
        texte = transcrire_parole(langue=langue)
        if not texte:
            continue
        
        try:
            print(f"Recognized text: {texte}")  # Message de débogage
            
            # Vérifier si la commande commence par "play" ou un mot clé similaire
            if texte.lower().startswith(("play", "jouer", "placer")):
                parts = texte.split()
                
                if len(parts) == 2:
                    # Exemple : "play C3"
                    row = parts[1][1:]  # Extraire la partie numérique (ligne)
                    col = parts[1][0].upper()  # Extraire la partie alphabétique (colonne)
                elif len(parts) == 3:
                    # Exemple : "play C 3"
                    row = parts[2]
                    col = parts[1].upper()
                else:
                    print("Incorrect format, try again.")
                    continue
                
                # Convertir la colonne (lettre) en index (A=0, B=1, C=2, ...)
                col = ord(col) - ord('A')
                
                # Convertir la ligne (numéro) en index (1=0, 2=1, 3=2, ...)
                row = int(row) - 1
                
                if 0 <= row < 8 and 0 <= col < 8:
                    print(f"Parsed coordinates: row={row}, col={col}")
                    return row, col
                else:
                    print("Coordinates out of bounds, try again.")
            else:
                print("Command not recognized. Please start with 'play'.")
        except ValueError:
            print("Incorrect format, try again.")
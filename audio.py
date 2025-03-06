import speech_recognition as sr
from word2number import w2n

def transcrire_parole():
    recognizer = sr.Recognizer()
    
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source)  # Ajuster au bruit ambiant
        print("Speak now...")

        while True:
            print("Listening...")
            audio = recognizer.listen(source)  # Capturer l'audio

            try:
                texte = recognizer.recognize_google(audio, language="en-US")  # Reconnaissance en anglais
                print("You said:", texte)
                return texte
            except sr.UnknownValueError:
                print("I didn't understand.")
            except sr.RequestError:
                print("Connection error with the speech recognition service.")
            return None

def obtenir_coordonnees():
    while True:
        texte = transcrire_parole()
        if texte:
            try:
                print(f"Recognized text: {texte}")  # Debugging message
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

                    col = w2n.word_to_num(col)
                    print(f"Parsed row: {row}, col: {col}")  # Debugging message
                    row = ord(row) - 65  # Convertir la lettre en numéro de ligne
                    if 0 <= row < 8 and 0 <= col < 8:
                        return row, col
                    else:
                        print("Coordinates out of bounds, try again.")
                else:
                    print("Incorrect format, try again.")
            except ValueError:
                print("Incorrect format, try again.")

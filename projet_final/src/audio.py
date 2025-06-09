"""
Module de reconnaissance vocale HORS LIGNE pour le jeu Othello
Version Vosk optimisée pour Raspberry Pi
"""
import pyaudio
import numpy as np
import time
import json
import re

# Essayer d'importer Vosk
try:
    import vosk
    VOSK_AVAILABLE = True
    print("✅ Vosk available for offline speech recognition")
except ImportError:
    VOSK_AVAILABLE = False
    print("⚠️ Vosk not installed - falling back to basic pattern detection")

class VoskVoiceRecognizer:
    """Reconnaissance vocale Vosk optimisée pour Raspberry Pi"""
    
    def __init__(self):
        self.sample_rate = 16000
        self.chunk_size = 4096  # Plus gros chunk pour Raspberry Pi
        self.channels = 1
        self.format = pyaudio.paInt16
        self.model = None
        self.recognizer = None
        
        if VOSK_AVAILABLE:
            self.load_model()
    
    def load_model(self):
        """Charge le modèle Vosk (petit modèle pour Raspberry Pi)"""
        try:
            print("🧠 Loading Vosk model (this may take a moment)...")
            
            # Utiliser le modèle petit par défaut
            # À télécharger depuis: https://alphacephei.com/vosk/models
            model_path = "vosk-model-small-en-us-0.15"
            
            try:
                self.model = vosk.Model(model_path)
                self.recognizer = vosk.KaldiRecognizer(self.model, self.sample_rate)
                print("✅ Vosk model loaded successfully")
                return True
            except:
                print(f"❌ Could not load model from {model_path}")
                print("💡 Please download: wget https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip")
                print("💡 Then extract it to the project folder")
                return False
                
        except Exception as e:
            print(f"❌ Error loading Vosk model: {e}")
            return False
    
    def listen_with_vosk(self, timeout=5, language="en", verbose=True):
        """Reconnaissance vocale avec Vosk"""
        if not self.model:
            print("❌ Vosk model not loaded")
            return None
            
        print("🎤 Listening with Vosk (offline speech recognition)...")
        if language == "en":
            print("🗣️  Say coordinates clearly: 'C three' or 'E five'")
        elif language == "fr":
            print("🗣️  Dites les coordonnées clairement: 'C trois' ou 'E cinq'")
        
        print("=" * 50)
        print("🔍 DETECTION LOG:")
        
        try:
            audio = pyaudio.PyAudio()
            
            stream = audio.open(
                format=self.format,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                frames_per_buffer=self.chunk_size
            )
            
            start_time = time.time()
            all_partial_results = []
            
            while time.time() - start_time < timeout:
                data = stream.read(self.chunk_size, exception_on_overflow=False)
                
                if self.recognizer.AcceptWaveform(data):
                    # Phrase complète reconnue
                    result = json.loads(self.recognizer.Result())
                    text = result.get('text', '').strip()
                    
                    if text:
                        print(f"📝 COMPLETE: '{text}'")
                        coords = self.parse_coordinates(text, language)
                        if coords:
                            print("=" * 50)
                            stream.stop_stream()
                            stream.close()
                            audio.terminate()
                            return coords
                else:
                    # Résultat partiel
                    partial = json.loads(self.recognizer.PartialResult())
                    partial_text = partial.get('partial', '')
                    if partial_text and partial_text not in all_partial_results:
                        all_partial_results.append(partial_text)
                        if verbose:
                            print(f"🔊 PARTIAL: '{partial_text}'")
            
            # Récupérer le résultat final
            final_result = json.loads(self.recognizer.FinalResult())
            final_text = final_result.get('text', '').strip()
            
            if final_text:
                print(f"📝 FINAL: '{final_text}'")
                coords = self.parse_coordinates(final_text, language)
                if coords:
                    print("=" * 50)
                    stream.stop_stream()
                    stream.close()
                    audio.terminate()
                    return coords
            
            print("❌ No coordinates recognized")
            print("🗂️  All detected text:")
            for i, text in enumerate(all_partial_results + ([final_text] if final_text else []), 1):
                print(f"   {i}. '{text}'")
            print("=" * 50)
            
            stream.stop_stream()
            stream.close()
            audio.terminate()
            return None
            
        except Exception as e:
            print(f"❌ Vosk recognition error: {e}")
            return None
    
    def parse_coordinates(self, text, language="en"):
        """Parse les coordonnées du texte reconnu"""
        text = text.lower().strip()
        print(f"🔍 PARSING ({language}): '{text}'")
        
        if language == "en":
            # Patterns anglais avec gestion des confusions phonétiques
            patterns = [
                # Format: "c three", "e five", etc. avec variations phonétiques
                r'(a|b|c|d|e|f|g|h|bee|see|dee|e|ef|gee|aitch|he|i|ay|tea|pea|jay)\s*(one|two|three|four|five|six|seven|eight|for|too|to|tree|ate|won|1|2|3|4|5|6|7|8)',
                # Format: "c3", "e5", etc. 
                r'(a|b|c|d|e|f|g|h|bee|see|dee|e|ef|gee|aitch|he|i|ay|tea|pea|jay)\s*([1-8])',
                # Format: "play c three" avec variations
                r'(?:play|move|go)\s*(a|b|c|d|e|f|g|h|bee|see|dee|e|ef|gee|aitch|he|i|ay|tea|pea|jay)\s*(one|two|three|four|five|six|seven|eight|for|too|to|tree|ate|won|1|2|3|4|5|6|7|8)',
                # Patterns spéciaux pour les confusions communes
                r'deterring',  # "deterring" → "d three"
                r'(see|c)\s*for',  # "see for" → "c four"
                r'(bee|b)\s*tree',  # "bee tree" → "b three"
            ]
            
            # Mapping des mots vers chiffres
            word_to_num = {
                'one': '1', 'won': '1',    # "won" sounds like "one"
                'two': '2', 'too': '2', 'to': '2',  # "too" and "to" sound like "two"
                'three': '3', 'tree': '3', # "tree" sounds like "three"
                'four': '4', 'for': '4',   # "for" sounds like "four"
                'five': '5', 'six': '6', 'seven': '7', 
                'eight': '8', 'ate': '8'   # "ate" sounds like "eight"
            }
            
            # Mapping des variations phonétiques vers lettres
            phonetic_to_letter = {
                'a': 'A', 'ay': 'A',      # "ay" sounds like "A"
                'bee': 'B', 'b': 'B', 'pea': 'B',  # "pea" can sound like "B"
                'see': 'C', 'c': 'C', 'tea': 'C',  # "tea" can sound like "C" 
                'dee': 'D', 'd': 'D', 
                'e': 'E', 'i': 'E',       # "i" often confused with "E"
                'ef': 'F', 'f': 'F', 
                'gee': 'G', 'g': 'G', 'jay': 'G',  # "jay" can sound like "G"
                'aitch': 'H', 'he': 'H', 'h': 'H'  # "he" sounds like "H"
            }
            
            # Mapping spécial pour les confusions complètes
            special_mappings = {
                'deterring': ('D', '3'),  # "deterring" → D3
            }
            
        elif language == "fr":
            # Patterns français
            patterns = [
                # Format: "c trois", "e cinq", etc.
                r'([a-h])\s*(un|deux|trois|quatre|cinq|six|sept|huit|1|2|3|4|5|6|7|8)',
                # Format: "c3", "e5", etc.
                r'([a-h])\s*([1-8])',
                # Format: "jouer c trois"
                r'(?:jouer|placer|aller)\s*([a-h])\s*(un|deux|trois|quatre|cinq|six|sept|huit|1|2|3|4|5|6|7|8)',
            ]
            
            # Mapping français des mots vers chiffres
            word_to_num = {
                'un': '1', 'deux': '2', 'trois': '3', 'quatre': '4',
                'cinq': '5', 'six': '6', 'sept': '7', 'huit': '8'
            }
            
            # Pas de variations phonétiques en français pour l'instant
            phonetic_to_letter = {
                'a': 'A', 'b': 'B', 'c': 'C', 'd': 'D', 
                'e': 'E', 'f': 'F', 'g': 'G', 'h': 'H'
            }
        else:
            print(f"❌ Unsupported language: {language}")
            return None
        
        print(f"🔄 Testing {len(patterns)} patterns...")
        
        # D'abord, vérifier les mappings spéciaux
        if language == "en":
            for special_word, (col_letter, row_num) in special_mappings.items():
                if special_word in text:
                    print(f"🎯 SPECIAL MAPPING: '{special_word}' → {col_letter}{row_num}")
                    try:
                        col = ord(col_letter) - ord('A')
                        row = int(row_num) - 1
                        if 0 <= col < 8 and 0 <= row < 8:
                            notation = f"{col_letter}{row + 1}"
                            print(f"✅ PARSED (special): {notation} (row={row}, col={col})")
                            return (row, col)
                    except ValueError:
                        continue
        
        # Ensuite, tester les patterns réguliers
        for i, pattern in enumerate(patterns):
            print(f"   Pattern {i+1}: {pattern}")
            match = re.search(pattern, text)
            if match:
                # Vérifier si c'est un pattern spécial
                if i >= 3:  # Les patterns spéciaux sont à partir de l'index 3
                    # Pattern spécial détecté, utiliser le mapping direct
                    pass
                else:
                    col_word = match.group(1).lower()
                    row_word = match.group(2)
                    
                    print(f"   ➤ Found: column='{col_word}', row='{row_word}'")
                    
                    # Convertir la variation phonétique en lettre
                    col_letter = phonetic_to_letter.get(col_word, col_word.upper())
                    print(f"   🔄 Phonetic: '{col_word}' → '{col_letter}'")
                    
                    # Convertir le mot en chiffre si nécessaire
                    row_num = word_to_num.get(row_word, row_word)
                    print(f"   🔢 Number: '{row_word}' → '{row_num}'")
                    
                    try:
                        col = ord(col_letter) - ord('A')  # A=0, B=1, etc.
                        row = int(row_num) - 1  # 1=0, 2=1, etc.
                        
                        if 0 <= col < 8 and 0 <= row < 8:
                            notation = f"{col_letter}{row + 1}"
                            print(f"✅ PARSED: {notation} (row={row}, col={col})")
                            return (row, col)
                        else:
                            print(f"   ❌ Out of bounds: col={col}, row={row}")
                    except ValueError:
                        print(f"   ❌ Invalid number: '{row_word}' → '{row_num}'")
                        continue
            else:
                print(f"   ❌ No match for pattern {i+1}")
        
        print(f"❌ Could not parse coordinates from: '{text}'")
        print(f"💡 Examples: 'see three' (C3), 'bee five' (B5), 'dee one' (D1)")
        return None

class BasicVoiceDetector:
    """Détecteur audio basique - fallback si Vosk indisponible"""
    
    def __init__(self):
        self.sample_rate = 16000
        self.chunk_size = 1024
        self.channels = 1
        self.format = pyaudio.paInt16
        
    def listen_for_audio_pattern(self, timeout=5):
        """Écoute et analyse des patterns audio très basiques"""
        print("🎤 Using basic pattern detection (Vosk not available)")
        print("⚠️  This is NOT real speech recognition - just audio pattern detection")
        
        try:
            audio = pyaudio.PyAudio()
            
            stream = audio.open(
                format=self.format,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                frames_per_buffer=self.chunk_size
            )
            
            print(f"🎤 Recording for {timeout} seconds...")
            
            frames = []
            start_time = time.time()
            speech_detected = False
            
            while time.time() - start_time < timeout:
                try:
                    data = stream.read(self.chunk_size, exception_on_overflow=False)
                    frames.append(data)
                    
                    # Détection simple de parole
                    audio_data = np.frombuffer(data, dtype=np.int16)
                    energy = np.sum(audio_data ** 2) / len(audio_data)
                    
                    if energy > 2000:
                        speech_detected = True
                        print("🔊", end="", flush=True)
                    else:
                        print(".", end="", flush=True)
                        
                except Exception as e:
                    print(f"Audio read error: {e}")
                    break
            
            print(f"\n🔇 Recording finished. Speech detected: {speech_detected}")
            
            stream.stop_stream()
            stream.close()
            audio.terminate()
            
            if speech_detected:
                return self.basic_pattern_analysis(b''.join(frames))
            else:
                print("❌ No speech detected")
                return None
                
        except Exception as e:
            print(f"❌ Audio error: {e}")
            return None
    
    def basic_pattern_analysis(self, audio_data):
        """Analyse de patterns audio ultra-basique"""
        print("🧠 Analyzing audio patterns...")
        
        audio_array = np.frombuffer(audio_data, dtype=np.int16)
        
        # Stats audio basiques
        total_energy = np.sum(audio_array ** 2)
        duration = len(audio_array) / self.sample_rate
        
        print(f"📊 Duration: {duration:.2f}s, Energy: {total_energy}")
        
        if duration < 1.0:
            print("❌ Too short - say coordinates more clearly")
            return None
        
        if total_energy < 100000:
            print("❌ Too quiet - speak louder")
            return None
        
        # Mapping approximatif basé sur les stats
        energy_factor = (total_energy % 8000000) // 1000000  # 0-7
        duration_factor = int((duration * 4) % 8)  # 0-7
        
        col = max(0, min(7, energy_factor))
        row = max(0, min(7, duration_factor))
        
        col_letter = chr(ord('A') + col)
        row_number = row + 1
        
        print(f"🎯 Pattern-based guess: {col_letter}{row_number}")
        print("⚠️  This is just pattern matching, not real speech recognition!")
        
        return (row, col)

# Instances globales
if VOSK_AVAILABLE:
    voice_recognizer = VoskVoiceRecognizer()
    audio_detector = None
else:
    voice_recognizer = None
    audio_detector = BasicVoiceDetector()

def test_microphone():
    """Test simple du microphone"""
    print("🎤 Testing microphone...")
    try:
        audio = pyaudio.PyAudio()
        
        stream = audio.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=16000,
            input=True,
            frames_per_buffer=1024
        )
        
        print("🎤 Recording 2 seconds test...")
        speech_detected = False
        
        for i in range(32):  # 2 secondes
            data = stream.read(1024)
            audio_data = np.frombuffer(data, dtype=np.int16)
            energy = np.sum(audio_data ** 2) / len(audio_data)
            if energy > 1000:
                speech_detected = True
                print("🔊", end="", flush=True)
            else:
                print(".", end="", flush=True)
        
        print(f"\n✅ Microphone test complete. Speech detected: {speech_detected}")
        
        stream.stop_stream()
        stream.close()
        audio.terminate()
        return True
        
    except Exception as e:
        print(f"❌ Microphone test failed: {e}")
        return False

def obtenir_coordonnees_offline(langue="en-US", timeout=5):
    """Version hors ligne avec Vosk si disponible, sinon pattern detection"""
    # Convertir le format langue (en-US → en, fr-FR → fr)
    lang_code = langue.split('-')[0]
    
    if VOSK_AVAILABLE and voice_recognizer and voice_recognizer.model:
        return voice_recognizer.listen_with_vosk(timeout=timeout, language=lang_code, verbose=True)
    elif audio_detector:
        return audio_detector.listen_for_audio_pattern(timeout=timeout)
    else:
        print("❌ No recognition method available")
        return None

def transcrire_parole_offline(langue="en-US", timeout=10):
    """Version hors ligne pour compatibilité"""
    coordinates = obtenir_coordonnees_offline(langue, timeout)
    if coordinates:
        row, col = coordinates
        notation = chr(ord('A') + col) + str(row + 1)
        return f"coordinate {notation}"
    return None

def transcrire_parole(langue="en-US", timeout=10):
    """Fallback vers la version hors ligne"""
    return transcrire_parole_offline(langue, timeout)

def obtenir_coordonnees(langue="en-US"):
    """Version principale - Vosk si disponible, sinon pattern detection"""
    if VOSK_AVAILABLE:
        print("🔊 Using Vosk offline speech recognition")
    else:
        print("🔊 Using basic audio pattern detection (install vosk for better results)")
    
    if not test_microphone():
        print("❌ Microphone test failed")
        return None
    
    coordinates = obtenir_coordonnees_offline(langue, timeout=6)
    
    if coordinates:
        row, col = coordinates
        print(f"✅ Result: row={row}, col={col}")
        return row, col
    
    print("❌ No coordinates detected")
    return None
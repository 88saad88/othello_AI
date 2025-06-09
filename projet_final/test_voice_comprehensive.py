#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import os
sys.path.append('src')

from audio import VoskVoiceRecognizer

def test_phonetic_variations():
    """Test toutes les variations phonétiques"""
    
    print("🧪 TESTING PHONETIC VARIATIONS")
    print("=" * 50)
    
    recognizer = VoskVoiceRecognizer()
    
    # Test cases avec variations phonétiques
    test_cases = [
        # Variations de lettres
        ("see three", "C3"),
        ("bee five", "B5"), 
        ("dee one", "D1"),
        ("he two", "H2"),
        ("i four", "E4"),  # "i" → E
        ("ay seven", "A7"),  # "ay" → A
        ("tea six", "C6"),   # "tea" → C
        ("pea eight", "B8"), # "pea" → B
        ("jay one", "G1"),   # "jay" → G
        
        # Variations de chiffres
        ("c for", "C4"),     # "for" → four
        ("a too", "A2"),     # "too" → two
        ("a to", "A2"),      # "to" → two  
        ("a two", "A2"),     # "two" → two
        ("b tree", "B3"),    # "tree" → three
        ("d ate", "D8"),     # "ate" → eight
        ("f won", "F1"),     # "won" → one
        
        # Combinaisons complexes
        ("see for", "C4"),
        ("bee tree", "B3"),
        ("he ate", "H8"),
        ("i too", "E2"),
        ("i to", "E2"),      # "to" → two
        ("i two", "E2"),     # "two" → two
        
        # Phrases avec mots supplémentaires
        ("play see three", "C3"),
        ("move bee for", "B4"),
        ("go he won", "H1"),
        ("play a to", "A2"),     # "to" → two
        ("move c two", "C2"),    # "two" → two
    ]
    
    success_count = 0
    total_count = len(test_cases)
    
    for test_input, expected in test_cases:
        print(f"\n🔍 Testing: '{test_input}' → {expected}")
        result = recognizer.parse_coordinates(test_input, "en")
        
        if result:
            row, col = result
            actual = f"{chr(ord('A') + col)}{row + 1}"
            if actual == expected:
                print(f"✅ SUCCESS: {actual}")
                success_count += 1
            else:
                print(f"❌ FAILED: expected {expected}, got {actual}")
        else:
            print(f"❌ FAILED: no coordinates parsed")
    
    print(f"\n📊 RESULTS: {success_count}/{total_count} tests passed")
    print(f"📈 Success rate: {success_count/total_count*100:.1f}%")

if __name__ == "__main__":
    test_phonetic_variations() 
import numpy as np
import tensorflow as tf
from tensorflow import keras
from keras import layers

class OthelloAI:
    def __init__(self, model_path=None):
        if model_path:
            self._load_tflite_model(model_path)
        else:
            self.model = self._build_network()
    
    def _build_network(self):
        """CNN structure"""
        inputs = keras.Input(shape=(8, 8, 3))
        x = layers.Conv2D(64, (3, 3), padding='same', activation='relu')(inputs)
        x = layers.BatchNormalization()(x)
        x = layers.Conv2D(128, (3, 3), padding='same', activation='relu')(x)
        x = layers.BatchNormalization()(x)
        # strategy 
        strat = layers.Conv2D(2, (1, 1), activation='relu')(x)
        strat = layers.Flatten()(strat)
        strat = layers.Dense(64, activation='softmax', name='strat')(strat)

        return keras.Model(inputs=inputs, outputs=strat)
    



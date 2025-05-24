import numpy as np
import tensorflow as tf

"""
Interface for running predictions on an Othello board using a TensorFlow Lite model.
"""



class OthelloTFLiteAI: 

    """
    Initialize the TFLite interpreter with the given model.
    """

    def __init__(self, tflite_path):
        self.interpreter = tf.lite.Interpreter(model_path=tflite_path)
        self.interpreter.allocate_tensors()
        self.input_details = self.interpreter.get_input_details()
        self.output_details = self.interpreter.get_output_details()

        "Validation to make sure that the model s input and output tensors are correct before starting the inference."
        if not self.input_details or not self.output_details:
            raise ValueError("Model input/output details could not be retrieved.")

    def predict_next_move_probabilities(self, board_state):
        input_data = np.expand_dims(board_state.astype(np.float32), axis=0)
        self.interpreter.set_tensor(self.input_details[0]['index'], input_data)
        self.interpreter.invoke()
        policy = self.interpreter.get_tensor(self.output_details[0]['index'])[0]
        return policy

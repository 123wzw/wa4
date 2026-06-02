import numpy as np
from collections import deque
from typing import Dict, Tuple, List

class EmotionSmoother:
    def __init__(self, window_size: int = 5, weights: List[float] = None):
        self.window_size = window_size
        self.history = deque(maxlen=window_size)
        self.emotion_labels = ['positive', 'negative', 'surprise']
        
        if weights is None:
            self.weights = np.array([0.1, 0.15, 0.2, 0.25, 0.3])
        else:
            self.weights = np.array(weights)
            if len(self.weights) != window_size:
                raise ValueError(f"Weights length ({len(self.weights)}) must match window_size ({window_size})")
            self.weights = self.weights / np.sum(self.weights)
        
        self.last_smoothed = {
            'positive': 0.33,
            'negative': 0.33,
            'surprise': 0.34
        }
    
    def smooth(self, raw_probs: Dict[str, float]) -> Tuple[str, float, Dict[str, float]]:
        self.history.append(raw_probs)
        
        if len(self.history) < self.window_size:
            padding_needed = self.window_size - len(self.history)
            padded = list(self.history) + [self.last_smoothed] * padding_needed
        else:
            padded = list(self.history)
        
        prob_matrix = np.array([
            [p[label] for label in self.emotion_labels]
            for p in padded
        ])
        
        smoothed_probs = np.zeros(3)
        for i in range(self.window_size):
            smoothed_probs += self.weights[i] * prob_matrix[i]
        
        smoothed_probs = smoothed_probs / np.sum(smoothed_probs)
        
        smoothed_dict = {
            label: float(prob)
            for label, prob in zip(self.emotion_labels, smoothed_probs)
        }
        
        max_idx = np.argmax(smoothed_probs)
        emotion = self.emotion_labels[max_idx]
        confidence = float(smoothed_probs[max_idx])
        
        self.last_smoothed = smoothed_dict
        
        return emotion, confidence, smoothed_dict
    
    def reset(self):
        self.history.clear()
        self.last_smoothed = {
            'positive': 0.33,
            'negative': 0.33,
            'surprise': 0.34
        }
    
    def get_history(self) -> List[Dict[str, float]]:
        return list(self.history)
    
    def get_window_info(self) -> Dict:
        return {
            'window_size': self.window_size,
            'current_size': len(self.history),
            'weights': self.weights.tolist(),
            'last_smoothed': self.last_smoothed
        }
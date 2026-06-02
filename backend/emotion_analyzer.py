import torch
import numpy as np
from transformers import DistilBertTokenizer, DistilBertForSequenceClassification
import time
from typing import Tuple, Dict, List

class EmotionAnalyzer:
    def __init__(self):
        self.emotion_labels = ['positive', 'negative', 'surprise']
        self.model_name = 'distilbert-base-uncased-finetuned-sst-2-english'
        self._load_model()
    
    def _load_model(self):
        print("Loading BERT model...")
        start_time = time.time()
        self.tokenizer = DistilBertTokenizer.from_pretrained(self.model_name)
        base_model = DistilBertForSequenceClassification.from_pretrained(self.model_name)
        self.device = torch.device('cpu')
        base_model.to(self.device)
        base_model.eval()
        
        self.base_model = base_model
        self.surprise_keywords = [
            'wow', 'amazing', 'incredible', 'unbelievable', 'omg', 'oh my god',
            'wtf', 'what the', 'no way', 'really', 'seriously', '哇', '天哪', '我的天',
            '真的假的', '不可能', '震惊', '惊喜', '意外', '没想到'
        ]
        
        load_time = time.time() - start_time
        print(f"Model loaded in {load_time:.2f}s")
    
    def analyze(self, text: str) -> Tuple[str, float, Dict[str, float]]:
        start_time = time.time()
        
        inputs = self.tokenizer(
            text,
            truncation=True,
            padding=True,
            return_tensors='pt',
            max_length=64
        ).to(self.device)
        
        with torch.no_grad():
            outputs = self.base_model(**inputs)
            logits = outputs.logits
            base_probs = torch.softmax(logits, dim=1).cpu().numpy()[0]
        
        text_lower = text.lower()
        surprise_score = self._calc_surprise_score(text_lower)
        
        final_probs = self._adjust_emotions(base_probs, surprise_score)
        
        max_idx = np.argmax(final_probs)
        emotion = self.emotion_labels[max_idx]
        confidence = float(final_probs[max_idx])
        
        prob_distribution = {
            label: float(prob)
            for label, prob in zip(self.emotion_labels, final_probs)
        }
        
        inference_time = (time.time() - start_time) * 1000
        print(f"Analysis: '{text}' -> {emotion} ({confidence:.2f}) [{inference_time:.1f}ms]")
        
        return emotion, confidence, prob_distribution
    
    def _calc_surprise_score(self, text: str) -> float:
        score = 0.0
        for keyword in self.surprise_keywords:
            if keyword in text:
                score += 0.3
        exclamation_count = text.count('!')
        if exclamation_count > 0:
            score += min(exclamation_count * 0.1, 0.3)
        
        question_count = text.count('?')
        if question_count > 0:
            score += min(question_count * 0.1, 0.2)
        
        return min(score, 0.8)
    
    def _adjust_emotions(self, base_probs, surprise_score):
        positive = base_probs[1]
        negative = base_probs[0]
        surprise = surprise_score * 0.5 + max(positive, negative) * 0.3
        
        total = positive + negative + surprise
        if total > 0:
            positive /= total
            negative /= total
            surprise /= total
        
        return np.array([positive, negative, surprise])
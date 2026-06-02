import json
import time
import os
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import threading

class DataRecorder:
    def __init__(self, data_dir: str = "emotion_data"):
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)
        
        self.current_hour = self._get_hour_key()
        self.hourly_data = self._load_or_create_hourly_data(self.current_hour)
        
        self.lock = threading.Lock()
        self._start_auto_flush()
    
    def _get_hour_key(self, timestamp: float = None) -> str:
        if timestamp is None:
            timestamp = time.time()
        dt = datetime.fromtimestamp(timestamp)
        return dt.strftime("%Y-%m-%d_%H")
    
    def _get_hour_filepath(self, hour_key: str) -> str:
        return os.path.join(self.data_dir, f"emotion_{hour_key}.json")
    
    def _load_or_create_hourly_data(self, hour_key: str) -> Dict:
        filepath = self._get_hour_filepath(hour_key)
        if os.path.exists(filepath):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                pass
        
        return {
            "hour_key": hour_key,
            "start_time": time.time(),
            "end_time": None,
            "total_messages": 0,
            "emotion_counts": {
                "positive": 0,
                "negative": 0,
                "surprise": 0
            },
            "emotion_prob_sums": {
                "positive": 0.0,
                "negative": 0.0,
                "surprise": 0.0
            },
            "emotion_distribution": {
                "positive": 0.33,
                "negative": 0.33,
                "surprise": 0.34
            },
            "minute_buckets": {},
            "raw_messages": []
        }
    
    def record(self, emotion: str, confidence: float, 
               prob_distribution: Dict[str, float], 
               original_text: str, timestamp: float = None):
        if timestamp is None:
            timestamp = time.time()
        
        with self.lock:
            hour_key = self._get_hour_key(timestamp)
            
            if hour_key != self.current_hour:
                self._flush_hour_data()
                self.current_hour = hour_key
                self.hourly_data = self._load_or_create_hourly_data(hour_key)
            
            data = self.hourly_data
            data["total_messages"] += 1
            data["emotion_counts"][emotion] += 1
            
            for label, prob in prob_distribution.items():
                data["emotion_prob_sums"][label] += prob
            
            total = sum(data["emotion_counts"].values())
            if total > 0:
                for label in data["emotion_distribution"]:
                    data["emotion_distribution"][label] = (
                        data["emotion_counts"][label] / total
                    )
            
            minute_key = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d_%H:%M")
            if minute_key not in data["minute_buckets"]:
                data["minute_buckets"][minute_key] = {
                    "count": 0,
                    "emotion_counts": {"positive": 0, "negative": 0, "surprise": 0},
                    "emotion_distribution": {"positive": 0.33, "negative": 0.33, "surprise": 0.34}
                }
            
            bucket = data["minute_buckets"][minute_key]
            bucket["count"] += 1
            bucket["emotion_counts"][emotion] += 1
            
            bucket_total = sum(bucket["emotion_counts"].values())
            if bucket_total > 0:
                for label in bucket["emotion_distribution"]:
                    bucket["emotion_distribution"][label] = (
                        bucket["emotion_counts"][label] / bucket_total
                    )
            
            if len(data["raw_messages"]) < 1000:
                data["raw_messages"].append({
                    "timestamp": timestamp,
                    "text": original_text,
                    "emotion": emotion,
                    "confidence": confidence,
                    "prob_distribution": prob_distribution
                })
            
            data["end_time"] = timestamp
    
    def _flush_hour_data(self):
        data = self.hourly_data
        data["end_time"] = time.time()
        
        filepath = self._get_hour_filepath(self.current_hour)
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"Emotion data saved: {filepath}")
        except Exception as e:
            print(f"Error saving emotion data: {e}")
    
    def _start_auto_flush(self):
        def auto_flush():
            while True:
                time.sleep(60)
                with self.lock:
                    try:
                        self._flush_hour_data()
                    except Exception as e:
                        print(f"Auto flush error: {e}")
        
        thread = threading.Thread(target=auto_flush, daemon=True)
        thread.start()
    
    def get_current_hour_data(self) -> Dict:
        with self.lock:
            return dict(self.hourly_data)
    
    def get_hour_data(self, hour_key: str) -> Optional[Dict]:
        filepath = self._get_hour_filepath(hour_key)
        if os.path.exists(filepath):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return None
        return None
    
    def get_recent_hours(self, hours: int = 24) -> List[Dict]:
        result = []
        now = datetime.now()
        
        for i in range(hours):
            dt = now - timedelta(hours=i)
            hour_key = dt.strftime("%Y-%m-%d_%H")
            data = self.get_hour_data(hour_key)
            if data:
                result.append(data)
        
        return result
    
    def get_emotion_trend(self, hours: int = 6) -> Dict:
        hour_data_list = self.get_recent_hours(hours)
        
        trend = {
            "timestamps": [],
            "positive": [],
            "negative": [],
            "surprise": [],
            "total_messages": []
        }
        
        for data in sorted(hour_data_list, key=lambda x: x["hour_key"]):
            trend["timestamps"].append(data["hour_key"])
            trend["positive"].append(data["emotion_distribution"]["positive"])
            trend["negative"].append(data["emotion_distribution"]["negative"])
            trend["surprise"].append(data["emotion_distribution"]["surprise"])
            trend["total_messages"].append(data["total_messages"])
        
        return trend
    
    def get_summary(self) -> Dict:
        current = self.get_current_hour_data()
        recent = self.get_recent_hours(24)
        
        total_24h = sum(d["total_messages"] for d in recent)
        emotion_counts_24h = {"positive": 0, "negative": 0, "surprise": 0}
        
        for d in recent:
            for label in emotion_counts_24h:
                emotion_counts_24h[label] += d["emotion_counts"][label]
        
        total_counts = sum(emotion_counts_24h.values())
        distribution_24h = {}
        if total_counts > 0:
            for label in emotion_counts_24h:
                distribution_24h[label] = emotion_counts_24h[label] / total_counts
        else:
            distribution_24h = {"positive": 0.33, "negative": 0.33, "surprise": 0.34}
        
        return {
            "current_hour": current,
            "24h_summary": {
                "total_messages": total_24h,
                "emotion_counts": emotion_counts_24h,
                "emotion_distribution": distribution_24h
            },
            "data_files": len(recent),
            "data_dir": self.data_dir
        }
    
    def flush(self):
        with self.lock:
            self._flush_hour_data()
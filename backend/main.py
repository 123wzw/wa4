from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import time
import json
import os
from typing import Optional, Dict
from emotion_analyzer import EmotionAnalyzer
from emotion_smoother import EmotionSmoother
from data_recorder import DataRecorder

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

emotion_analyzer = EmotionAnalyzer()
emotion_smoother = EmotionSmoother(window_size=5)
data_recorder = DataRecorder(data_dir=os.path.join(os.path.dirname(__file__), "emotion_data"))

class DanmakuRequest(BaseModel):
    text: str
    use_smoothing: Optional[bool] = True

class EmotionResponse(BaseModel):
    emotion: str
    confidence: float
    processing_time: float
    prob_distribution: Dict[str, float]
    smoothed: Optional[bool] = False
    raw_emotion: Optional[str] = None
    raw_confidence: Optional[float] = None
    raw_distribution: Optional[Dict[str, float]] = None

@app.post("/analyze", response_model=EmotionResponse)
async def analyze_text(request: DanmakuRequest):
    start_time = time.time()
    
    raw_emotion, raw_confidence, raw_dist = emotion_analyzer.analyze(request.text)
    
    if request.use_smoothing:
        emotion, confidence, smoothed_dist = emotion_smoother.smooth(raw_dist)
        smoothed = True
    else:
        emotion, confidence, smoothed_dist = raw_emotion, raw_confidence, raw_dist
        smoothed = False
    
    processing_time = (time.time() - start_time) * 1000
    
    data_recorder.record(
        emotion=emotion,
        confidence=confidence,
        prob_distribution=smoothed_dist,
        original_text=request.text,
        timestamp=time.time()
    )
    
    return EmotionResponse(
        emotion=emotion,
        confidence=confidence,
        processing_time=processing_time,
        prob_distribution=smoothed_dist,
        smoothed=smoothed,
        raw_emotion=raw_emotion if smoothed else None,
        raw_confidence=raw_confidence if smoothed else None,
        raw_distribution=raw_dist if smoothed else None
    )

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("WebSocket client connected")
    
    smoother = EmotionSmoother(window_size=5)
    
    try:
        while True:
            data = await websocket.receive_text()
            start_time = time.time()
            
            try:
                message = json.loads(data)
                
                if message.get("type") == "ping":
                    await websocket.send_json({
                        "type": "pong",
                        "timestamp": time.time(),
                        "server_time": time.time()
                    })
                    continue
                
                use_smoothing = message.get("use_smoothing", True)
                text = message.get("text", "")
                
                raw_emotion, raw_confidence, raw_dist = emotion_analyzer.analyze(text)
                
                if use_smoothing:
                    emotion, confidence, smoothed_dist = smoother.smooth(raw_dist)
                else:
                    emotion, confidence, smoothed_dist = raw_emotion, raw_confidence, raw_dist
                
                processing_time = (time.time() - start_time) * 1000
                
                data_recorder.record(
                    emotion=emotion,
                    confidence=confidence,
                    prob_distribution=smoothed_dist,
                    original_text=text,
                    timestamp=time.time()
                )
                
                response = {
                    "type": "emotion",
                    "emotion": emotion,
                    "confidence": confidence,
                    "processing_time": processing_time,
                    "prob_distribution": smoothed_dist,
                    "smoothed": use_smoothing,
                    "original_text": text,
                    "timestamp": time.time()
                }
                
                if use_smoothing:
                    response["raw_emotion"] = raw_emotion
                    response["raw_confidence"] = raw_confidence
                    response["raw_distribution"] = raw_dist
                
                await websocket.send_json(response)
                
            except json.JSONDecodeError:
                await websocket.send_json({"error": "Invalid JSON format"})
                
    except WebSocketDisconnect:
        print("WebSocket client disconnected")
    except Exception as e:
        print(f"WebSocket error: {e}")

@app.get("/health")
async def health_check():
    return {
        "status": "ok",
        "timestamp": time.time(),
        "smoother_window": emotion_smoother.get_window_info(),
        "data_recorder": data_recorder.get_summary()
    }

@app.get("/api/stats/current")
async def get_current_stats():
    return data_recorder.get_current_hour_data()

@app.get("/api/stats/summary")
async def get_summary():
    return data_recorder.get_summary()

@app.get("/api/stats/trend")
async def get_trend(hours: int = 6):
    if hours < 1 or hours > 72:
        raise HTTPException(status_code=400, detail="Hours must be between 1 and 72")
    return data_recorder.get_emotion_trend(hours=hours)

@app.get("/api/stats/hour/{hour_key}")
async def get_hour_stats(hour_key: str):
    data = data_recorder.get_hour_data(hour_key)
    if data is None:
        raise HTTPException(status_code=404, detail=f"No data for hour: {hour_key}")
    return data

@app.get("/api/stats/recent")
async def get_recent_stats(hours: int = 24):
    if hours < 1 or hours > 168:
        raise HTTPException(status_code=400, detail="Hours must be between 1 and 168")
    return {
        "hours": hours,
        "data": data_recorder.get_recent_hours(hours=hours)
    }

@app.post("/api/smoother/reset")
async def reset_smoother():
    emotion_smoother.reset()
    return {"status": "ok", "message": "Smoother reset"}

@app.get("/api/smoother/info")
async def get_smoother_info():
    return emotion_smoother.get_window_info()
"""
FastAPI REST API Server for Time Tracker Backend
Provides endpoints for C# WPF frontend to communicate with Python tracking backend
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Dict, List, Optional
import uvicorn
import asyncio
from datetime import datetime
import threading
from tracker import BackendTracker, DataManager
import json

app = FastAPI(title="Time Tracker API", version="2.0.0")

# Enable CORS for C# WPF application
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global tracker instance
tracker: Optional[BackendTracker] = None
data_manager = DataManager()
websocket_connections: List[WebSocket] = []

# Pydantic models for API requests/responses
class AppTimeData(BaseModel):
    app_name: str
    time_seconds: float
    percentage: float

class TodayResponse(BaseModel):
    date: str
    apps: List[AppTimeData]
    total_time: float
    is_paused: bool
    current_app: Optional[str]
    current_window: Optional[str]

class HistoricalDataResponse(BaseModel):
    date: str
    apps: List[AppTimeData]
    total_time: float

class StatusResponse(BaseModel):
    status: str
    message: str

class TrackerStatus(BaseModel):
    is_running: bool
    is_paused: bool
    current_app: Optional[str]
    current_window: Optional[str]

class GoalItem(BaseModel):
    target_type: str  # "app" or "category" or "total"
    target_name: str  # app name or category name or "total"
    limit_seconds: float
    is_limit: bool    # True for limit (max), False for goal (min)
    enabled: bool

class GoalsRequest(BaseModel):
    daily_goals: List[GoalItem]
    app_limits: List[GoalItem]

class DateRangeRequest(BaseModel):
    start_date: str
    end_date: str

# Helper functions
def calculate_app_percentages(app_times: Dict[str, float]) -> List[AppTimeData]:
    """Calculate percentages and format app data"""
    total_time = sum(app_times.values())
    apps = []
    
    print(f"\n=== Calculating percentages for {len(app_times)} apps ===")
    
    for app_name, time_seconds in app_times.items():
        percentage = (time_seconds / total_time * 100) if total_time > 0 else 0
        
        print(f"App: {app_name}, Time: {time_seconds}s, Percentage: {percentage}%")
        
        apps.append(AppTimeData(
            app_name=app_name,
            time_seconds=round(time_seconds, 2),
            percentage=round(percentage, 2)
        ))
    # Sort by time spent (descending)
    apps.sort(key=lambda x: x.time_seconds, reverse=True)
    print(f"Total apps to return: {len(apps)}\n")
    return apps

async def broadcast_update(message: dict):
    """Broadcast updates to all connected WebSocket clients"""
    disconnected = []
    for websocket in websocket_connections:
        try:
            await websocket.send_json(message)
        except:
            disconnected.append(websocket)
    
    # Remove disconnected clients
    for ws in disconnected:
        websocket_connections.remove(ws)

def setup_tracker_callbacks():
    """Setup callbacks for tracker events"""
    global tracker
    
    # These will be called from tracker threads, so we need to handle async carefully
    def on_activity_changed(app_name: str, window_title: str):
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.create_task(broadcast_update({
                    "type": "activity_changed",
                    "app_name": app_name,
                    "window_title": window_title,
                    "timestamp": datetime.now().isoformat()
                }))
        except Exception as e:
            print(f"Error broadcasting activity change: {e}")
    
    def on_time_updated(app_times: Dict[str, float]):
        try:
            apps = calculate_app_percentages(app_times)
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.create_task(broadcast_update({
                    "type": "time_updated",
                    "apps": [app.dict() for app in apps],
                    "total_time": sum(app_times.values()),
                    "timestamp": datetime.now().isoformat()
                }))
        except Exception as e:
            print(f"Error broadcasting time update: {e}")
    
    def on_status_changed(status: str):
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.create_task(broadcast_update({
                    "type": "status_changed",
                    "status": status,
                    "timestamp": datetime.now().isoformat()
                }))
        except Exception as e:
            print(f"Error broadcasting status change: {e}")
    
    # Connect signals (using Qt signals if available)
    if tracker and hasattr(tracker, 'activity_changed') and tracker.activity_changed is not None:
        tracker.activity_changed.connect(on_activity_changed)
        tracker.time_updated.connect(on_time_updated)
        tracker.status_changed.connect(on_status_changed)

# API Endpoints

@app.get("/")
async def root():
    """API health check"""
    return {"status": "running", "message": "Time Tracker API v2.0", "tracker_active": tracker is not None}

@app.get("/api/status", response_model=TrackerStatus)
async def get_status():
    """Get current tracker status"""
    global tracker
    if not tracker:
        return TrackerStatus(
            is_running=False,
            is_paused=False,
            current_app=None,
            current_window=None
        )
    
    return TrackerStatus(
        is_running=not tracker.stop_tracking,
        is_paused=tracker.pause_tracking,
        current_app=tracker.current_app if tracker.current_app else None,
        current_window=tracker.current_window if tracker.current_window else None
    )

@app.post("/api/start")
async def start_tracking():
    """Start time tracking"""
    global tracker
    
    if tracker and not tracker.stop_tracking:
        return StatusResponse(status="already_running", message="Tracker is already running")
    
    # Create new tracker instance
    tracker = BackendTracker(console_mode=False)
    setup_tracker_callbacks()
    tracker.start_tracking()
    
    return StatusResponse(status="started", message="Tracking started successfully")

@app.post("/api/stop")
async def stop_tracking():
    """Stop time tracking"""
    global tracker
    
    if not tracker:
        return StatusResponse(status="not_running", message="Tracker is not running")
    
    tracker.stop()
    tracker = None
    
    return StatusResponse(status="stopped", message="Tracking stopped successfully")

@app.post("/api/pause")
async def pause_tracking():
    """Pause/resume time tracking"""
    global tracker
    
    if not tracker:
        return StatusResponse(status="error", message="Tracker is not running")
    
    tracker.toggle_pause()
    status = "paused" if tracker.pause_tracking else "resumed"
    
    return StatusResponse(status=status, message=f"Tracking {status}")

@app.get("/api/today", response_model=TodayResponse)
async def get_today_data():
    """Get today's tracking data"""
    global tracker
    
    # Get data from file if tracker is running, or directly from data manager
    if tracker:
        with tracker.lock:
            app_times = tracker.app_times.copy()
        is_paused = tracker.pause_tracking
        current_app = tracker.current_app
        current_window = tracker.current_window
    else:
        app_times = data_manager.get_today_data()
        is_paused = False
        current_app = None
        current_window = None
    
    apps = calculate_app_percentages(app_times)
    total_time = sum(app_times.values())
    
    return TodayResponse(
        date=datetime.now().strftime("%Y-%m-%d"),
        apps=apps,
        total_time=round(total_time, 2),
        is_paused=is_paused,
        current_app=current_app,
        current_window=current_window
    )

@app.get("/api/today/full")
async def get_today_full_data():
    """Get today's full structured data (new format)"""
    data = data_manager.load_data()
    
    if not data:
        # Return empty structure if no data yet
        return {
            "Date": datetime.now().date().isoformat(),
            "TotalTimeTracked": 0,
            "TotalTimeSeconds": 0,
            "Apps": [],
            "Timeline": [],
            "TimelineEntries": [],
            "LastUpdated": datetime.now().isoformat()
        }
    
    return data

@app.get("/api/history/dates")
async def get_history_dates():
    """Get all dates with tracking data"""
    dates = data_manager.get_all_dates()
    return {"dates": dates}

@app.get("/api/history/{date}", response_model=HistoricalDataResponse)
async def get_historical_data(date: str):
    """Get tracking data for specific date"""
    # Load full structured data from file
    data = data_manager.load_data(date)
    
    if not data or "Apps" not in data:
        return HistoricalDataResponse(
            date=date,
            apps=[],
            total_time=0
        )
    
    # Convert structured data to API format
    app_times = {}
    for app in data["Apps"]:
        app_times[app["ProcessName"]] = app["TimeSpentSeconds"]
    
    apps = calculate_app_percentages(app_times)
    total_time = data.get("TotalTimeSeconds", sum(app_times.values()))
    
    return HistoricalDataResponse(
        date=date,
        apps=apps,
        total_time=round(total_time, 2)
    )

    return JSONResponse(content=data)

@app.get("/api/goals", response_model=GoalsRequest)
async def get_goals():
    """Get current user goals"""
    return data_manager.get_goals()

@app.post("/api/goals")
async def save_goals(goals: GoalsRequest):
    """Save user goals"""
    if data_manager.save_goals(goals.dict()):
        return StatusResponse(status="saved", message="Goals saved successfully")
    return StatusResponse(status="error", message="Failed to save goals")

@app.get("/api/history/range")
async def get_history_range(start_date: str, end_date: str):
    """Get history for a date range"""
    dates = data_manager.get_all_dates()
    result = {}
    
    start = datetime.strptime(start_date, "%Y-%m-%d").date()
    end = datetime.strptime(end_date, "%Y-%m-%d").date()
    
    for date_str in dates:
        try:
            current = datetime.strptime(date_str, "%Y-%m-%d").date()
            if start <= current <= end:
                data = data_manager.load_data(date_str)
                if data:
                    result[date_str] = data
        except:
            continue
            
    return result

@app.websocket("/ws/updates")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    await websocket.accept()
    websocket_connections.append(websocket)
    
    try:
        # Send initial data
        await websocket.send_json({
            "type": "connected",
            "message": "Connected to Time Tracker",
            "timestamp": datetime.now().isoformat()
        })
        
        # Keep connection alive and receive messages
        while True:
            data = await websocket.receive_text()
            # Handle any client messages if needed
            
    except WebSocketDisconnect:
        websocket_connections.remove(websocket)
    except Exception as e:
        print(f"WebSocket error: {e}")
        if websocket in websocket_connections:
            websocket_connections.remove(websocket)

def run_server(host: str = "127.0.0.1", port: int = 8000):
    """Run the FastAPI server"""
    print(f"Starting Time Tracker API Server on {host}:{port}")
    print("API Documentation available at: http://127.0.0.1:8000/docs")
    uvicorn.run(app, host=host, port=port, log_level="info")

if __name__ == "__main__":
    # Auto-start tracker when server starts
    tracker = BackendTracker(console_mode=False)
    setup_tracker_callbacks()
    tracker.start_tracking()
    
    # Run the server
    run_server()

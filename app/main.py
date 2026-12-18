"""Main FastAPI application for Smart Agriculture Monitoring System"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from contextlib import asynccontextmanager
import asyncio
import base64
import hmac
import os
from starlette.datastructures import Headers
from starlette.responses import PlainTextResponse
import json
from datetime import datetime
from typing import List, Dict, Set

from app.database import init_db, engine
from app.models import Base
from app.config import settings
from app.api import smartfarm, fields, sensors, irrigation, alerts, dashboard
from app.scheduler import scheduler_lifespan


# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[int, Set[WebSocket]] = {}  # field_id -> set of websockets
        self.all_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket, field_id: int = None):
        await websocket.accept()
        self.all_connections.add(websocket)
        if field_id:
            if field_id not in self.active_connections:
                self.active_connections[field_id] = set()
            self.active_connections[field_id].add(websocket)

    def disconnect(self, websocket: WebSocket, field_id: int = None):
        self.all_connections.discard(websocket)
        if field_id and field_id in self.active_connections:
            self.active_connections[field_id].discard(websocket)
            if not self.active_connections[field_id]:
                del self.active_connections[field_id]

    async def send_personal_message(self, message: str, websocket: WebSocket):
        try:
            await websocket.send_text(message)
        except:
            pass

    async def broadcast_to_field(self, field_id: int, message: dict):
        if field_id in self.active_connections:
            dead_connections = set()
            for connection in self.active_connections[field_id]:
                try:
                    await connection.send_json(message)
                except:
                    dead_connections.add(connection)
            for conn in dead_connections:
                self.active_connections[field_id].discard(conn)

    async def broadcast_all(self, message: dict):
        dead_connections = set()
        for connection in self.all_connections:
            try:
                await connection.send_json(message)
            except:
                dead_connections.add(connection)
        for conn in dead_connections:
            self.all_connections.discard(conn)


manager = ConnectionManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    init_db()
    print("Database initialized")
    print(f"Smart Agriculture System v{settings.app_version} started")

    # Start scheduler within the lifespan
    from app.scheduler import start_scheduler, stop_scheduler
    start_scheduler()

    yield

    # Shutdown
    stop_scheduler()
    print("Shutting down...")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Smart Agriculture Monitoring System - Monitor soil moisture, temperature, humidity, rainfall and manage irrigation across multiple fields",
    lifespan=lifespan
)

class BackendAccess:
    """Keep discovery and health public while protecting farm data on Railway."""
    def __init__(self, app):
        self.app = app
        key = os.getenv("BACKEND_API_KEY")
        if not key and os.getenv("RAILWAY_SERVICE_ID"):
            raise RuntimeError("BACKEND_API_KEY is required on Railway")
        self.expected = b"Basic " + base64.b64encode(f"admin:{key}".encode()) if key else None

    async def __call__(self, scope, receive, send):
        if self.expected and scope["type"] in ("http", "websocket") and scope["path"] not in ("/", "/health"):
            auth = Headers(scope=scope).get("authorization", "").encode("latin1")
            if not hmac.compare_digest(auth, self.expected):
                if scope["type"] == "websocket":
                    await send({"type": "websocket.close", "code": 1008})
                    return
                response = PlainTextResponse("Login required", status_code=401,
                                             headers={} if scope.get("path") not in ("/docs", "/openapi.json", "/redoc") else {"WWW-Authenticate": 'Basic realm="Smart Agriculture"'})
                return await response(scope, receive, send)
        await self.app(scope, receive, send)


# Handle browser preflight before requiring authentication.
app.add_middleware(BackendAccess)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(smartfarm.router)
app.include_router(fields.router)
app.include_router(sensors.router)
app.include_router(irrigation.router)
app.include_router(alerts.router)
app.include_router(dashboard.router)


# WebSocket endpoints
@app.websocket("/ws/{field_id}")
async def websocket_field_endpoint(websocket: WebSocket, field_id: int):
    """WebSocket endpoint for real-time field data"""
    await manager.connect(websocket, field_id)
    try:
        while True:
            # Keep connection alive, listen for client messages
            data = await websocket.receive_text()
            # Echo back or process commands
            try:
                msg = json.loads(data)
                if msg.get("type") == "ping":
                    await manager.send_personal_message(json.dumps({"type": "pong", "timestamp": datetime.utcnow().isoformat()}), websocket)
            except:
                pass
    except WebSocketDisconnect:
        manager.disconnect(websocket, field_id)


@app.websocket("/ws")
async def websocket_global_endpoint(websocket: WebSocket):
    """Global WebSocket endpoint for all fields"""
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            try:
                msg = json.loads(data)
                if msg.get("type") == "ping":
                    await manager.send_personal_message(json.dumps({"type": "pong", "timestamp": datetime.utcnow().isoformat()}), websocket)
            except:
                pass
    except WebSocketDisconnect:
        manager.disconnect(websocket)


# Root endpoint
@app.get("/")
async def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "description": "Smart Agriculture Monitoring System",
        "endpoints": {
            "fields": "/fields",
            "sensors": "/sensors",
            "irrigation": "/irrigation",
            "alerts": "/alerts",
            "dashboard": "/dashboard",
            "websocket": "/ws/{field_id}",
            "docs": "/docs",
            "redoc": "/redoc"
        }
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": settings.app_version
    }


# Function to broadcast sensor updates (called from background tasks)
async def broadcast_sensor_update(field_id: int, sensor_type: str, value: float, unit: str, timestamp: datetime):
    """Broadcast sensor reading update to WebSocket clients"""
    message = {
        "type": "sensor_update",
        "field_id": field_id,
        "sensor_type": sensor_type,
        "value": value,
        "unit": unit,
        "timestamp": timestamp.isoformat()
    }
    await manager.broadcast_to_field(field_id, message)
    await manager.broadcast_all(message)


async def broadcast_alert(alert_data: dict):
    """Broadcast alert to WebSocket clients"""
    message = {
        "type": "alert",
        **alert_data
    }
    field_id = alert_data.get("field_id")
    if field_id:
        await manager.broadcast_to_field(field_id, message)
    await manager.broadcast_all(message)


async def broadcast_irrigation_event(event_data: dict):
    """Broadcast irrigation event to WebSocket clients"""
    message = {
        "type": "irrigation_event",
        **event_data
    }
    field_id = event_data.get("field_id")
    if field_id:
        await manager.broadcast_to_field(field_id, message)
    await manager.broadcast_all(message)


# Export manager for use in other modules
app.state.ws_manager = manager
app.state.broadcast_sensor_update = broadcast_sensor_update
app.state.broadcast_alert = broadcast_alert
app.state.broadcast_irrigation_event = broadcast_irrigation_event


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )

import json
from datetime import datetime, timezone
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

def now() -> str:
    return datetime.now(timezone.utc).isoformat()

class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}

    async def connect(self, username: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[username] = websocket

    def disconnect(self, username: str):
        self.active_connections.pop(username, None)

    async def broadcast(self, message: dict, exclude: str | None = None):
        for name, ws in list(self.active_connections.items()):
            if name == exclude:
                continue
            try:
                await ws.send_json(message)
            except Exception:
                self.disconnect(name)

manager = ConnectionManager()

def system_message(text: str) -> dict:
    return {"type": "system", "username": "system", "text": text, "timestamp": now()}

@app.websocket("/ws/{username}")
async def websocket_endpoint(websocket: WebSocket, username: str):
    if username in manager.active_connections:
        await websocket.accept()
        await websocket.send_json(system_message(f"Имя {username} уже занято"))
        await websocket.close(code=1008)
        return
    
    await manager.connect(username, websocket)
    await manager.broadcast(system_message(f"{username} присоединился к чату"), exclude=username)

    try:
        while True:
            try:
                data = await websocket.receive_json()
                if not isinstance(data, dict):
                    continue
                text = str(data.get("text", "")).strip()
            except (json.JSONDecodeError, ValueError, TypeError):
                continue

            if not text:
                continue
            await manager.broadcast({
                "type": "message", "username": username, "text": text, "timestamp": now()
            })
    except WebSocketDisconnect:
        manager.disconnect(username)
        await manager.broadcast(system_message(f"{username} покинул чат"))
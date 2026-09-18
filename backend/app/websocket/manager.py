import json
import logging
from typing import Dict, Set
from fastapi import WebSocket

logger = logging.getLogger("consentsms.websocket")


class ConnectionManager:
    def __init__(self):
        # Map user_id -> Set of active WebSockets
        self.user_connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        if user_id not in self.user_connections:
            self.user_connections[user_id] = set()
        self.user_connections[user_id].add(websocket)
        logger.info(f"WebSocket client connected for user {user_id}")

    def disconnect(self, websocket: WebSocket, user_id: str):
        if user_id in self.user_connections:
            self.user_connections[user_id].discard(websocket)
            if not self.user_connections[user_id]:
                del self.user_connections[user_id]
        logger.info(f"WebSocket client disconnected for user {user_id}")

    async def broadcast_to_user(self, user_id: str, message: dict):
        if user_id in self.user_connections:
            disconnected = set()
            payload = json.dumps(message)
            for ws in list(self.user_connections[user_id]):
                try:
                    await ws.send_text(payload)
                except Exception as e:
                    logger.warning(f"Failed to send WS message: {e}")
                    disconnected.add(ws)
            
            for ws in disconnected:
                self.disconnect(ws, user_id)


manager = ConnectionManager()

from typing import Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, status
from sqlalchemy import select
from app.database import AsyncSessionLocal
from app.models.device import Device
from app.security.tokens import decode_access_token
from app.websocket.manager import manager

router = APIRouter(tags=["WebSockets"])


@router.websocket("/ws/devices/{device_id}")
async def websocket_device_endpoint(
    websocket: WebSocket,
    device_id: str,
    token: Optional[str] = Query(None)
):
    if not token:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    user_id = payload["sub"]

    # Enforce strict ownership: verify device_id belongs to this authenticated user
    async with AsyncSessionLocal() as session:
        res = await session.execute(
            select(Device).where(Device.id == device_id, Device.user_id == user_id)
        )
        device = res.scalar_one_or_none()
        if not device:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return

    await manager.connect(websocket, user_id)
    
    try:
        # Send initial confirmation message
        await websocket.send_json({
            "type": "connection_established",
            "device_id": device_id,
            "status": "connected"
        })
        
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)
    except Exception:
        manager.disconnect(websocket, user_id)

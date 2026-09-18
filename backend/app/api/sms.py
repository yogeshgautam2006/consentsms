from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.models.device import Device
from app.schemas.sms import SMSEventCreate, SMSEventAck, SMSMessageListResponse
from app.security.dependencies import get_current_user, get_current_device
from app.services.sms_service import process_sms_event, get_device_messages, delete_sms_message
from app.websocket.manager import manager

router = APIRouter(tags=["SMS Synchronization"])


@router.post("/sms/events", response_model=SMSEventAck, status_code=status.HTTP_200_OK)
async def create_sms_event_endpoint(
    event: SMSEventCreate,
    device: Device = Depends(get_current_device),
    db: AsyncSession = Depends(get_db),
):
    ack, sms = await process_sms_event(db, device, event)

    # Publish WebSocket notification if message was successfully saved (not a duplicate)
    if ack.accepted and not ack.duplicate and sms:
        ws_payload = {
            "type": "sms.received",
            "device_id": device.id,
            "message": {
                "id": sms.id,
                "sender": sms.sender,
                "body": sms.body,
                "received_at": sms.received_at.isoformat()
            }
        }
        await manager.broadcast_to_user(device.user_id, ws_payload)

    return ack


@router.get("/devices/{device_id}/messages", response_model=SMSMessageListResponse)
async def get_messages_endpoint(
    device_id: str,
    sender: Optional[str] = Query(None, description="Filter by sender number/name"),
    query: Optional[str] = Query(None, description="Search in sender or body"),
    start_date: Optional[datetime] = Query(None, description="Filter messages received on or after datetime"),
    end_date: Optional[datetime] = Query(None, description="Filter messages received on or before datetime"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Page size"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_device_messages(
        db=db,
        user_id=user.id,
        device_id=device_id,
        sender=sender,
        query=query,
        start_date=start_date,
        end_date=end_date,
        page=page,
        page_size=page_size
    )


@router.delete("/devices/{device_id}/messages/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_message_endpoint(
    device_id: str,
    message_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await delete_sms_message(db, user.id, device_id, message_id)
    return None

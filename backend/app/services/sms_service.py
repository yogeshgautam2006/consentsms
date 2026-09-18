from datetime import datetime, timezone
from typing import Optional, List, Tuple
from fastapi import HTTPException, status
from sqlalchemy import select, func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.device import Device
from app.models.sms import SMSMessage
from app.schemas.sms import SMSEventCreate, SMSEventAck, SMSMessageOut, SMSMessageListResponse
from app.services.audit_service import log_audit_event


async def process_sms_event(
    db: AsyncSession,
    device: Device,
    event: SMSEventCreate
) -> Tuple[SMSEventAck, Optional[SMSMessage]]:
    """Process incoming SMS event from an authenticated device."""
    # 1. Update device heartbeat
    device.last_seen_at = datetime.now(timezone.utc)

    # 2. Check if synchronization is enabled on device
    if not device.sync_enabled:
        return SMSEventAck(
            accepted=False,
            duplicate=False,
            reason="Synchronization is disabled for this device"
        ), None

    # 3. Check for existing duplicate record
    stmt = select(SMSMessage).where(
        SMSMessage.device_id == device.id,
        SMSMessage.external_message_id == event.external_message_id
    )
    res = await db.execute(stmt)
    existing = res.scalar_one_or_none()

    if existing:
        return SMSEventAck(
            accepted=True,
            message_id=existing.id,
            duplicate=True
        ), existing

    # 4. Insert new message record
    try:
        sms = SMSMessage(
            device_id=device.id,
            external_message_id=event.external_message_id,
            sender=event.sender,
            body=event.body,
            received_at=event.received_at
        )
        db.add(sms)
        await db.flush()
        return SMSEventAck(
            accepted=True,
            message_id=sms.id,
            duplicate=False
        ), sms
    except IntegrityError:
        await db.rollback()
        # Fallback query in case of race condition duplicate insertion
        res = await db.execute(stmt)
        existing = res.scalar_one_or_none()
        if existing:
            return SMSEventAck(
                accepted=True,
                message_id=existing.id,
                duplicate=True
            ), existing
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to store SMS event due to database integrity error"
        )


async def get_device_messages(
    db: AsyncSession,
    user_id: str,
    device_id: str,
    sender: Optional[str] = None,
    query: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    page: int = 1,
    page_size: int = 20
) -> SMSMessageListResponse:
    # Validate device ownership first
    stmt_device = select(Device).where(Device.id == device_id, Device.user_id == user_id)
    res_device = await db.execute(stmt_device)
    device = res_device.scalar_one_or_none()
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found or access denied"
        )

    base_query = select(SMSMessage).where(SMSMessage.device_id == device_id)

    if sender:
        base_query = base_query.where(SMSMessage.sender.ilike(f"%{sender}%"))
    if query:
        base_query = base_query.where(
            or_(
                SMSMessage.sender.ilike(f"%{query}%"),
                SMSMessage.body.ilike(f"%{query}%")
            )
        )
    if start_date:
        base_query = base_query.where(SMSMessage.received_at >= start_date)
    if end_date:
        base_query = base_query.where(SMSMessage.received_at <= end_date)

    # Count total
    count_stmt = select(func.count()).select_from(base_query.subquery())
    total_res = await db.execute(count_stmt)
    total = total_res.scalar() or 0

    # Paginate
    offset = (page - 1) * page_size
    items_stmt = base_query.order_by(SMSMessage.received_at.desc()).offset(offset).limit(page_size)
    items_res = await db.execute(items_stmt)
    messages = items_res.scalars().all()

    return SMSMessageListResponse(
        total=total,
        items=[SMSMessageOut.model_validate(m) for m in messages],
        page=page,
        page_size=page_size
    )


async def delete_sms_message(
    db: AsyncSession,
    user_id: str,
    device_id: str,
    message_id: str
) -> None:
    # Verify device ownership
    stmt_device = select(Device).where(Device.id == device_id, Device.user_id == user_id)
    res_device = await db.execute(stmt_device)
    device = res_device.scalar_one_or_none()
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found or access denied"
        )

    stmt_msg = select(SMSMessage).where(SMSMessage.id == message_id, SMSMessage.device_id == device_id)
    res_msg = await db.execute(stmt_msg)
    msg = res_msg.scalar_one_or_none()

    if not msg:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found"
        )

    await log_audit_event(
        db,
        action="message_deleted",
        user_id=user_id,
        device_id=device_id,
        details=f"Message ID {message_id} deleted by user"
    )

    await db.delete(msg)
    await db.flush()

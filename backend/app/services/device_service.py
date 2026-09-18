from datetime import datetime, timezone, timedelta
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.device import Device
from app.models.user import User
from app.schemas.device import DeviceRegisterRequest, DeviceRegisterResponse, DeviceOut, DeviceSyncStatusRequest
from app.security.tokens import generate_device_token, hash_device_token
from app.services.audit_service import log_audit_event


def calculate_device_status(last_seen_at: datetime) -> str:
    now = datetime.now(timezone.utc)
    if last_seen_at.tzinfo is None:
        last_seen_at = last_seen_at.replace(tzinfo=timezone.utc)
    if now - last_seen_at < timedelta(seconds=60):
        return "ONLINE"
    return "OFFLINE"


async def register_device(
    db: AsyncSession,
    user: User,
    req: DeviceRegisterRequest
) -> DeviceRegisterResponse:
    raw_token = generate_device_token()
    token_hash = hash_device_token(raw_token)

    # Check existing device identifier for this user
    stmt = select(Device).where(
        Device.user_id == user.id,
        Device.device_identifier == req.device_identifier
    )
    res = await db.execute(stmt)
    existing_device = res.scalar_one_or_none()

    if existing_device:
        existing_device.device_name = req.device_name
        existing_device.auth_token_hash = token_hash
        existing_device.platform = req.platform
        existing_device.app_version = req.app_version
        existing_device.last_seen_at = datetime.now(timezone.utc)
        device = existing_device
    else:
        device = Device(
            user_id=user.id,
            device_name=req.device_name,
            device_identifier=req.device_identifier,
            auth_token_hash=token_hash,
            platform=req.platform,
            app_version=req.app_version,
            sync_enabled=True,
            last_seen_at=datetime.now(timezone.utc)
        )
        db.add(device)
    
    await db.flush()

    await log_audit_event(
        db,
        action="device_registered",
        user_id=user.id,
        device_id=device.id,
        details=f"Name: {device.device_name}, Platform: {device.platform}"
    )

    return DeviceRegisterResponse(
        device_id=device.id,
        device_token=raw_token,
        device_name=device.device_name,
        sync_enabled=device.sync_enabled
    )


async def get_user_devices(db: AsyncSession, user_id: str) -> List[DeviceOut]:
    stmt = select(Device).where(Device.user_id == user_id).order_by(Device.created_at.desc())
    res = await db.execute(stmt)
    devices = res.scalars().all()
    
    out = []
    for d in devices:
        d_out = DeviceOut.model_validate(d)
        d_out.status = calculate_device_status(d.last_seen_at)
        out.append(d_out)
    return out


async def get_device_by_id(db: AsyncSession, user_id: str, device_id: str) -> DeviceOut:
    stmt = select(Device).where(Device.id == device_id, Device.user_id == user_id)
    res = await db.execute(stmt)
    device = res.scalar_one_or_none()
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found or access denied"
        )
    d_out = DeviceOut.model_validate(device)
    d_out.status = calculate_device_status(device.last_seen_at)
    return d_out


async def update_device_heartbeat(db: AsyncSession, device: Device) -> DeviceOut:
    device.last_seen_at = datetime.now(timezone.utc)
    await db.flush()
    d_out = DeviceOut.model_validate(device)
    d_out.status = "ONLINE"
    return d_out


async def update_device_sync_status(
    db: AsyncSession,
    device: Device,
    sync_enabled: bool
) -> DeviceOut:
    device.sync_enabled = sync_enabled
    device.last_seen_at = datetime.now(timezone.utc)
    await db.flush()

    await log_audit_event(
        db,
        action="sync_status_changed",
        user_id=device.user_id,
        device_id=device.id,
        details=f"Sync enabled set to {sync_enabled}"
    )

    d_out = DeviceOut.model_validate(device)
    d_out.status = calculate_device_status(device.last_seen_at)
    return d_out


async def revoke_device(db: AsyncSession, user_id: str, device_id: str) -> None:
    stmt = select(Device).where(Device.id == device_id, Device.user_id == user_id)
    res = await db.execute(stmt)
    device = res.scalar_one_or_none()
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found or access denied"
        )
    
    await log_audit_event(
        db,
        action="device_revoked",
        user_id=user_id,
        device_id=device_id,
        details=f"Device {device.device_name} revoked"
    )
    
    await db.delete(device)
    await db.flush()

from typing import List
from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.models.device import Device
from app.schemas.device import (
    DeviceRegisterRequest,
    DeviceRegisterResponse,
    DeviceOut,
    DeviceSyncStatusRequest,
)
from app.security.dependencies import get_current_user, get_current_device, get_current_auth_actor, AuthActor
from app.services.device_service import (
    register_device,
    get_user_devices,
    get_device_by_id,
    update_device_heartbeat,
    update_device_sync_status,
    revoke_device,
)

router = APIRouter(prefix="/devices", tags=["Devices"])


@router.post("/register", response_model=DeviceRegisterResponse, status_code=status.HTTP_201_CREATED)
async def register_device_endpoint(
    req: DeviceRegisterRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await register_device(db, user, req)


@router.get("", response_model=List[DeviceOut])
async def list_devices_endpoint(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_user_devices(db, user.id)


@router.get("/{device_id}", response_model=DeviceOut)
async def get_device_endpoint(
    device_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_device_by_id(db, user.id, device_id)


@router.post("/{device_id}/heartbeat", response_model=DeviceOut)
async def device_heartbeat_endpoint(
    device_id: str,
    device: Device = Depends(get_current_device),
    db: AsyncSession = Depends(get_db),
):
    if device.id != device_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token does not match target device ID",
        )
    return await update_device_heartbeat(db, device)


@router.post("/{device_id}/sync-status", response_model=DeviceOut)
async def update_sync_status_endpoint(
    device_id: str,
    req: DeviceSyncStatusRequest,
    actor: AuthActor = Depends(get_current_auth_actor),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Device).where(Device.id == device_id))
    device = res.scalar_one_or_none()
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found",
        )

    # Authorization check: either device itself or device owner user
    if actor.is_device and actor.device.id != device_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Device token not authorized for this target device ID",
        )
    if actor.is_user and actor.user.id != device.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User not authorized for this device",
        )

    return await update_device_sync_status(db, device, req.sync_enabled)


@router.post("/{device_id}/revoke", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_device_by_device_or_user_endpoint(
    device_id: str,
    actor: AuthActor = Depends(get_current_auth_actor),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Device).where(Device.id == device_id))
    device = res.scalar_one_or_none()
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found",
        )

    if actor.is_device and actor.device.id != device_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Device token not authorized for this target device ID",
        )
    if actor.is_user and actor.user.id != device.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User not authorized for this device",
        )

    await revoke_device(db, device.user_id, device_id)
    return None


@router.delete("/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_device_endpoint(
    device_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await revoke_device(db, user.id, device_id)
    return None

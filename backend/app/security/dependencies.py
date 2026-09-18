from typing import Optional
from fastapi import Depends, HTTPException, Header, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.models.device import Device
from app.security.tokens import decode_access_token, hash_device_token

security = HTTPBearer(auto_error=False)


class AuthActor:
    def __init__(self, user: Optional[User] = None, device: Optional[Device] = None):
        self.user = user
        self.device = device

    @property
    def is_user(self) -> bool:
        return self.user is not None

    @property
    def is_device(self) -> bool:
        return self.device is not None


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    payload = decode_access_token(credentials.credentials)
    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user_id = payload["sub"]
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return user


async def get_current_device(
    x_device_token: Optional[str] = Header(None, alias="X-Device-Token"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> Device:
    token = None
    if x_device_token:
        token = x_device_token
    elif credentials and credentials.credentials:
        token = credentials.credentials

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Device authentication token missing (X-Device-Token or Bearer token required)",
        )
    
    token_hash = hash_device_token(token)
    result = await db.execute(select(Device).where(Device.auth_token_hash == token_hash))
    device = result.scalar_one_or_none()

    if not device:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid device credentials",
        )
    
    return device


async def get_current_auth_actor(
    x_device_token: Optional[str] = Header(None, alias="X-Device-Token"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> AuthActor:
    # 1. Try device token header
    if x_device_token:
        token_hash = hash_device_token(x_device_token)
        res = await db.execute(select(Device).where(Device.auth_token_hash == token_hash))
        device = res.scalar_one_or_none()
        if device:
            return AuthActor(device=device)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid device credentials",
        )

    # 2. Try Bearer token
    if credentials and credentials.credentials:
        token_str = credentials.credentials
        # Check if valid JWT user token
        payload = decode_access_token(token_str)
        if payload and "sub" in payload:
            user_id = payload["sub"]
            res = await db.execute(select(User).where(User.id == user_id))
            user = res.scalar_one_or_none()
            if user:
                return AuthActor(user=user)
        
        # Check if device token passed in Bearer
        token_hash = hash_device_token(token_str)
        res = await db.execute(select(Device).where(Device.auth_token_hash == token_hash))
        device = res.scalar_one_or_none()
        if device:
            return AuthActor(device=device)

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication credentials were not provided or are invalid",
        headers={"WWW-Authenticate": "Bearer"},
    )

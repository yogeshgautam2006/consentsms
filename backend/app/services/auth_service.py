from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse
from app.security.passwords import hash_password, verify_password
from app.security.tokens import create_access_token
from app.services.audit_service import log_audit_event


async def register_user(db: AsyncSession, req: RegisterRequest) -> User:
    result = await db.execute(select(User).where(User.email == req.email.lower()))
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists"
        )
    
    hashed_pwd = hash_password(req.password)
    new_user = User(
        email=req.email.lower(),
        password_hash=hashed_pwd
    )
    db.add(new_user)
    await db.flush()

    await log_audit_event(
        db,
        action="user_registered",
        user_id=new_user.id,
        details=f"Email: {new_user.email}"
    )
    return new_user


async def authenticate_user(db: AsyncSession, req: LoginRequest) -> TokenResponse:
    result = await db.execute(select(User).where(User.email == req.email.lower()))
    user = result.scalar_one_or_none()
    
    if not user or not verify_password(req.password, user.password_hash):
        await log_audit_event(
            db,
            action="login_failed",
            details=f"Attempted email: {req.email}"
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = create_access_token(user_id=user.id, email=user.email)
    await log_audit_event(
        db,
        action="login_success",
        user_id=user.id,
        details=f"Email: {user.email}"
    )
    
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user_id=user.id,
        email=user.email
    )

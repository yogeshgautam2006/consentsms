import secrets
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.device import Device
from app.models.enrollment import EnrollmentToken
from app.schemas.enrollment import EnrollmentCreateResponse, EnrollmentCompleteRequest, EnrollmentCompleteResponse
from app.security.tokens import generate_device_token, hash_device_token, hash_pairing_code
from app.services.audit_service import log_audit_event

ENROLLMENT_EXPIRY_MINUTES = 10


def generate_pairing_code() -> str:
    """Generate a secure, cryptographically random 6-digit numeric pairing code."""
    num = secrets.randbelow(900000) + 100000
    return f"{num:06d}"


async def create_enrollment_session(
    db: AsyncSession,
    user_id: str
) -> EnrollmentCreateResponse:
    """Create a short-lived, single-use device enrollment code for the authenticated user."""
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=ENROLLMENT_EXPIRY_MINUTES)

    # Invalidate any previous unused enrollment codes for this user to keep a clean state
    stmt_prev = select(EnrollmentToken).where(
        EnrollmentToken.user_id == user_id,
        EnrollmentToken.used == False
    )
    res_prev = await db.execute(stmt_prev)
    for prev_token in res_prev.scalars().all():
        prev_token.used = True

    # Generate unique pairing code and store only its HMAC-SHA256 digest
    code = generate_pairing_code()
    code_h = hash_pairing_code(code)
    for _ in range(5):
        existing = await db.execute(select(EnrollmentToken).where(EnrollmentToken.code_hash == code_h, EnrollmentToken.used == False))
        if not existing.scalar_one_or_none():
            break
        code = generate_pairing_code()
        code_h = hash_pairing_code(code)

    token = EnrollmentToken(
        user_id=user_id,
        code_hash=code_h,
        expires_at=expires_at,
        used=False
    )
    db.add(token)
    await db.flush()

    # Never log the raw pairing credential in audit logs
    await log_audit_event(
        db,
        action="enrollment_code_created",
        user_id=user_id,
        details="Short-lived device pairing code issued"
    )

    return EnrollmentCreateResponse(
        enrollment_code=code,
        expires_at=expires_at,
        expires_in_seconds=ENROLLMENT_EXPIRY_MINUTES * 60
    )


async def complete_enrollment_session(
    db: AsyncSession,
    req: EnrollmentCompleteRequest
) -> EnrollmentCompleteResponse:
    """Validate enrollment code, mark it used (single-use), and issue secure device credentials."""
    clean_code = req.enrollment_code.replace("-", "").strip()
    code_h = hash_pairing_code(clean_code)
    stmt = select(EnrollmentToken).where(EnrollmentToken.code_hash == code_h)
    res = await db.execute(stmt)
    token = res.scalar_one_or_none()

    if not token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid enrollment pairing code"
        )

    if token.used:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This enrollment pairing code has already been used"
        )

    now = datetime.now(timezone.utc)
    token_expiry = token.expires_at
    if token_expiry.tzinfo is None:
        token_expiry = token_expiry.replace(tzinfo=timezone.utc)

    if token_expiry < now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Enrollment pairing code has expired"
        )

    # Immediately consume the token - single-use guarantee
    token.used = True
    await db.flush()

    # Generate high-entropy device secret
    raw_device_token = generate_device_token()
    token_hash = hash_device_token(raw_device_token)

    # Check for existing device with same identifier for this account
    stmt_device = select(Device).where(
        Device.user_id == token.user_id,
        Device.device_identifier == req.device_identifier
    )
    res_device = await db.execute(stmt_device)
    existing_device = res_device.scalar_one_or_none()

    if existing_device:
        existing_device.device_name = req.device_name
        existing_device.auth_token_hash = token_hash
        existing_device.platform = req.platform
        existing_device.app_version = req.app_version
        existing_device.sync_enabled = True
        existing_device.last_seen_at = now
        device = existing_device
    else:
        device = Device(
            user_id=token.user_id,
            device_name=req.device_name,
            device_identifier=req.device_identifier,
            auth_token_hash=token_hash,
            platform=req.platform,
            app_version=req.app_version,
            sync_enabled=True,
            last_seen_at=now
        )
        db.add(device)

    await db.flush()

    # Log enrollment without exposing token
    await log_audit_event(
        db,
        action="device_enrolled",
        user_id=token.user_id,
        device_id=device.id,
        details=f"Device '{device.device_name}' paired successfully"
    )

    return EnrollmentCompleteResponse(
        device_id=device.id,
        device_token=raw_device_token,
        device_name=device.device_name,
        sync_enabled=device.sync_enabled
    )

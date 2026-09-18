from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.audit_log import AuditLog


async def log_audit_event(
    db: AsyncSession,
    action: str,
    user_id: Optional[str] = None,
    device_id: Optional[str] = None,
    details: Optional[str] = None,
) -> AuditLog:
    """Record an audit trail log entry for security and privacy verification."""
    audit_entry = AuditLog(
        user_id=user_id,
        device_id=device_id,
        action=action,
        details=details
    )
    db.add(audit_entry)
    await db.flush()
    return audit_entry

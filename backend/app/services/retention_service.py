import asyncio
import logging
from datetime import datetime, timedelta, timezone
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import AsyncSessionLocal
from app.models.sms import SMSMessage
from app.services.audit_service import log_audit_event

logger = logging.getLogger("consentsms.retention")


async def cleanup_expired_messages(db: AsyncSession) -> int:
    """Delete messages older than SMS_RETENTION_DAYS."""
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=settings.SMS_RETENTION_DAYS)
    stmt = delete(SMSMessage).where(SMSMessage.received_at < cutoff_date)
    res = await db.execute(stmt)
    deleted_count = res.rowcount or 0

    if deleted_count > 0:
        await log_audit_event(
            db,
            action="retention_cleanup",
            details=f"Deleted {deleted_count} messages older than {settings.SMS_RETENTION_DAYS} days (cutoff: {cutoff_date.isoformat()})"
        )
        logger.info(f"Retention cleanup completed: removed {deleted_count} messages.")

    return deleted_count


async def retention_cleanup_loop():
    """Background task running periodic retention cleanup."""
    logger.info("Starting background SMS retention cleanup task...")
    while True:
        try:
            async with AsyncSessionLocal() as session:
                await cleanup_expired_messages(session)
                await session.commit()
        except Exception as e:
            logger.error(f"Error during retention cleanup execution: {e}")
        
        # Sleep for configured interval
        await asyncio.sleep(settings.RETENTION_CLEANUP_INTERVAL_HOURS * 3600)

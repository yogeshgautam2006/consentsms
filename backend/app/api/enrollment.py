from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.schemas.enrollment import EnrollmentCreateResponse, EnrollmentCompleteRequest, EnrollmentCompleteResponse
from app.security.dependencies import get_current_user
from app.security.rate_limiter import pairing_create_rate_limiter, pairing_complete_rate_limiter
from app.services.enrollment_service import create_enrollment_session, complete_enrollment_session

router = APIRouter(prefix="/enrollment", tags=["Device Enrollment"])


@router.post("/create", response_model=EnrollmentCreateResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(pairing_create_rate_limiter)])
async def create_enrollment_endpoint(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate a short-lived, single-use pairing code for enrolling an authorized device."""
    return await create_enrollment_session(db, user.id)


@router.post("/complete", response_model=EnrollmentCompleteResponse, status_code=status.HTTP_200_OK, dependencies=[Depends(pairing_complete_rate_limiter)])
async def complete_enrollment_endpoint(
    req: EnrollmentCompleteRequest,
    db: AsyncSession = Depends(get_db),
):
    """Complete device enrollment using the short-lived pairing code and return device credentials."""
    return await complete_enrollment_session(db, req)

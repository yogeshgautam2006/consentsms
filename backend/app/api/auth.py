from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, UserOut
from app.services.auth_service import register_user, authenticate_user
from app.security.rate_limiter import auth_rate_limiter

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(auth_rate_limiter)])
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    return await register_user(db, req)


@router.post("/login", response_model=TokenResponse, dependencies=[Depends(auth_rate_limiter)])
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    return await authenticate_user(db, req)


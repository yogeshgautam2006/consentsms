import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional
import jwt

from app.config import settings


def create_access_token(user_id: str, email: str, expires_delta: Optional[timedelta] = None) -> str:
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode = {
        "sub": user_id,
        "email": email,
        "exp": expire,
        "iat": datetime.now(timezone.utc)
    }
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def decode_access_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except (jwt.PyJWTError, Exception):
        return None


def get_token_secret() -> str:
    return settings.DEVICE_TOKEN_SECRET or settings.JWT_SECRET


def generate_device_token() -> str:
    """Generate a high-entropy random token for device authentication."""
    return "devtok_" + secrets.token_urlsafe(32)


def hash_device_token(token: str) -> str:
    """Hash device token using HMAC-SHA256 for secure DB storage."""
    secret = get_token_secret()
    return hmac.new(
        secret.encode("utf-8"),
        token.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()


def verify_device_token(token: str, hashed_token: str) -> bool:
    """Constant-time verification of device token."""
    expected = hash_device_token(token)
    return hmac.compare_digest(expected, hashed_token)


def hash_pairing_code(code: str) -> str:
    """Hash 6-digit pairing code using HMAC-SHA256 so raw codes are never stored in plaintext."""
    clean = code.replace("-", "").strip().upper()
    secret = get_token_secret()
    return hmac.new(
        secret.encode("utf-8"),
        clean.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()

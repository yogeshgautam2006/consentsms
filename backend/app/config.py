import json
from typing import List, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "ConsentSMS Backend"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./consentsms.db"
    TEST_DATABASE_URL: str = "sqlite+aiosqlite:///:memory:"

    # Security
    JWT_SECRET: str = "consentsms_super_secret_jwt_key_development_32bytes"
    DEVICE_TOKEN_SECRET: Union[str, None] = None
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # Retention & Privacy
    SMS_RETENTION_DAYS: int = 30
    RETENTION_CLEANUP_INTERVAL_HOURS: int = 24

    # CORS & Server
    CORS_ORIGINS: Union[List[str], str] = ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"]
    ENVIRONMENT: str = "development"
    RATE_LIMIT_PER_MINUTE: int = 120

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            if v.startswith("[") and v.endswith("]"):
                try:
                    return json.loads(v)
                except Exception:
                    pass
            return [i.strip() for i in v.split(",") if i.strip()]
        return v

    @field_validator("CORS_ORIGINS")
    @classmethod
    def validate_cors_origins(cls, v: List[str], info) -> List[str]:
        env = info.data.get("ENVIRONMENT", "development")
        if env == "production" and ("*" in v or any(origin == "*" for origin in v)):
            raise ValueError("Wildcard CORS origins are strictly forbidden in production mode.")
        return v


settings = Settings()

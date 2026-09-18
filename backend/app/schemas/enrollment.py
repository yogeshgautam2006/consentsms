from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class EnrollmentCreateResponse(BaseModel):
    enrollment_code: str
    expires_at: datetime
    expires_in_seconds: int

    model_config = ConfigDict(from_attributes=True)


class EnrollmentCompleteRequest(BaseModel):
    enrollment_code: str = Field(..., min_length=4, max_length=16)
    device_name: str = Field(..., min_length=1, max_length=128)
    device_identifier: str = Field(..., min_length=1, max_length=128)
    platform: str = Field(default="Android", max_length=64)
    app_version: str = Field(default="1.0.0", max_length=32)


class EnrollmentCompleteResponse(BaseModel):
    device_id: str
    device_token: str
    device_name: str
    sync_enabled: bool

    model_config = ConfigDict(from_attributes=True)

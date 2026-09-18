from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class DeviceRegisterRequest(BaseModel):
    device_name: str = Field(..., min_length=1, max_length=128)
    device_identifier: str = Field(..., min_length=1, max_length=128)
    platform: str = Field(default="Android", max_length=64)
    app_version: str = Field(default="1.0.0", max_length=32)


class DeviceRegisterResponse(BaseModel):
    device_id: str
    device_token: str
    device_name: str
    sync_enabled: bool


class DeviceOut(BaseModel):
    id: str
    user_id: str
    device_name: str
    device_identifier: str
    platform: str
    app_version: str
    last_seen_at: datetime
    sync_enabled: bool
    created_at: datetime
    status: str = "OFFLINE"  # ONLINE, OFFLINE

    model_config = ConfigDict(from_attributes=True)


class DeviceSyncStatusRequest(BaseModel):
    sync_enabled: bool

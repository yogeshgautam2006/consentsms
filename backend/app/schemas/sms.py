from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict


class SMSEventCreate(BaseModel):
    external_message_id: str = Field(..., min_length=1, max_length=128)
    sender: str = Field(..., min_length=1, max_length=128)
    body: str = Field(..., min_length=1)
    received_at: datetime


class SMSEventAck(BaseModel):
    accepted: bool
    message_id: Optional[str] = None
    duplicate: bool = False
    reason: Optional[str] = None


class SMSMessageOut(BaseModel):
    id: str
    device_id: str
    external_message_id: str
    sender: str
    body: str
    received_at: datetime
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SMSMessageListResponse(BaseModel):
    total: int
    items: List[SMSMessageOut]
    page: int
    page_size: int

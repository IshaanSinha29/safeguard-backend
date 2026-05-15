from pydantic import BaseModel, field_validator
from datetime import datetime
from typing import Optional
import re


# ── User Schemas ──────────────────────────────────────────────

class UserCreate(BaseModel):
    name: str
    phone: str

class UserResponse(BaseModel):
    id: int
    name: str
    phone: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Emergency Contact Schemas ─────────────────────────────────

class ContactCreate(BaseModel):
    name: str
    phone: str
    trusted: bool = True

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v):
        # Accept 7–15 digits, optional leading +, spaces, dashes, parens
        cleaned = re.sub(r"[\s\-\(\)]", "", v)
        if not re.match(r"^\+?\d{7,15}$", cleaned):
            raise ValueError("Invalid phone number format")
        return v

class ContactResponse(BaseModel):
    id: int
    user_id: int
    name: str
    phone: str
    trusted: int   # stored as 0/1 in DB
    created_at: datetime

    model_config = {"from_attributes": True}


# ── SOS Alert Schemas ─────────────────────────────────────────

class SOSRequest(BaseModel):
    user_id: int
    latitude: float
    longitude: float

class SOSResponse(BaseModel):
    id: int
    user_id: int
    latitude: float
    longitude: float
    maps_link: str
    status: str
    triggered_at: datetime
    sms_sent_to: list[str] = []

    model_config = {"from_attributes": True}

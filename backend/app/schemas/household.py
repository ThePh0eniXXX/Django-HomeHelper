import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.membership import HouseholdRole


class HouseholdCreate(BaseModel):
    """Intentionally excludes owner_id — the creator is always taken from the
    verified identity, never from client input."""

    name: str = Field(min_length=1, max_length=150)
    default_language: str = Field(default="en", max_length=8)
    timezone: str = Field(default="UTC", max_length=64)
    currency: str = Field(default="USD", min_length=3, max_length=3)


class HouseholdUpdate(BaseModel):
    """Same rationale as HouseholdCreate: no owner_id here either — ownership
    transfer, if ever needed, gets its own explicit endpoint and authorization
    check, not a PATCH field."""

    name: str | None = Field(default=None, min_length=1, max_length=150)
    default_language: str | None = Field(default=None, max_length=8)
    timezone: str | None = Field(default=None, max_length=64)
    currency: str | None = Field(default=None, min_length=3, max_length=3)


class HouseholdRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    owner_id: uuid.UUID
    default_language: str
    timezone: str
    currency: str
    created_at: datetime
    updated_at: datetime


class HouseholdMemberRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: uuid.UUID
    display_name: str | None
    email: str | None
    role: HouseholdRole
    joined_at: datetime

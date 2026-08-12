import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.membership import HouseholdRole


class InvitationCreate(BaseModel):
    role: HouseholdRole = HouseholdRole.member
    ttl_hours: int | None = Field(default=None, gt=0, le=24 * 30)


class InvitationCreateResponse(BaseModel):
    """token is returned exactly once, here — it is never stored in plain
    text and never retrievable again after this response."""

    id: uuid.UUID
    token: str
    role: HouseholdRole
    expires_at: datetime


class InvitationAccept(BaseModel):
    pass


class HouseholdMembershipRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    household_id: uuid.UUID
    role: HouseholdRole
    joined_at: datetime

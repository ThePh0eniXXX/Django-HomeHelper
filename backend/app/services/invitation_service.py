import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import ConflictError, ForbiddenError, NotFoundError
from app.models.household import Household
from app.models.invitation import HouseholdInvitation
from app.models.membership import HouseholdMembership
from app.models.user import User
from app.schemas.invitation import InvitationCreate
from app.services.household_service import get_membership, require_admin


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


async def create_invitation(
    db: AsyncSession, household_id: uuid.UUID, requester_id: uuid.UUID, data: InvitationCreate
) -> tuple[HouseholdInvitation, str]:
    membership = await get_membership(db, household_id, requester_id)
    if membership is None:
        raise NotFoundError("Household not found")
    require_admin(membership)

    settings = get_settings()
    ttl_hours = data.ttl_hours or settings.invitation_ttl_hours

    raw_token = secrets.token_urlsafe(32)
    invitation = HouseholdInvitation(
        household_id=household_id,
        token_hash=_hash_token(raw_token),
        role=data.role,
        expires_at=datetime.now(UTC) + timedelta(hours=ttl_hours),
        created_by=requester_id,
    )
    db.add(invitation)
    await db.commit()
    await db.refresh(invitation)
    return invitation, raw_token


async def accept_invitation(db: AsyncSession, raw_token: str, user: User) -> HouseholdMembership:
    token_hash = _hash_token(raw_token)
    result = await db.execute(
        select(HouseholdInvitation).where(HouseholdInvitation.token_hash == token_hash)
    )
    invitation = result.scalar_one_or_none()
    if invitation is None:
        raise NotFoundError("Invitation not found")

    now = datetime.now(UTC)
    if invitation.revoked_at is not None:
        raise ForbiddenError("Invitation has been revoked")
    if invitation.accepted_at is not None:
        raise ConflictError("Invitation has already been accepted")
    if invitation.expires_at <= now:
        raise ForbiddenError("Invitation has expired")

    existing = await get_membership(db, invitation.household_id, user.id)
    if existing is not None:
        raise ConflictError("You are already a member of this household")

    household_check = await db.execute(
        select(Household).where(Household.id == invitation.household_id)
    )
    if household_check.scalar_one_or_none() is None:
        raise NotFoundError("Invitation not found")

    membership = HouseholdMembership(
        household_id=invitation.household_id, user_id=user.id, role=invitation.role
    )
    db.add(membership)
    invitation.accepted_at = now
    await db.commit()
    await db.refresh(membership)
    return membership

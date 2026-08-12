import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ForbiddenError, NotFoundError
from app.models.household import Household
from app.models.membership import HouseholdMembership, HouseholdRole
from app.models.user import User
from app.schemas.household import HouseholdCreate, HouseholdUpdate

_ADMIN_ROLES = (HouseholdRole.owner, HouseholdRole.admin)


async def create_household(db: AsyncSession, owner: User, data: HouseholdCreate) -> Household:
    household = Household(
        name=data.name,
        owner_id=owner.id,
        default_language=data.default_language,
        timezone=data.timezone,
        currency=data.currency,
    )
    db.add(household)
    await db.flush()

    db.add(
        HouseholdMembership(household_id=household.id, user_id=owner.id, role=HouseholdRole.owner)
    )
    await db.commit()
    await db.refresh(household)
    return household


async def list_households_for_user(db: AsyncSession, user_id: uuid.UUID) -> list[Household]:
    result = await db.execute(
        select(Household).join(HouseholdMembership).where(HouseholdMembership.user_id == user_id)
    )
    return list(result.scalars().all())


async def get_membership(
    db: AsyncSession, household_id: uuid.UUID, user_id: uuid.UUID
) -> HouseholdMembership | None:
    result = await db.execute(
        select(HouseholdMembership).where(
            HouseholdMembership.household_id == household_id,
            HouseholdMembership.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def get_household_for_member(
    db: AsyncSession, household_id: uuid.UUID, user_id: uuid.UUID
) -> Household:
    """Raises NotFoundError — not ForbiddenError — when the caller isn't a
    member. A household that a stranger can't prove membership in should be
    indistinguishable from one that doesn't exist (IDOR defense)."""

    membership = await get_membership(db, household_id, user_id)
    if membership is None:
        raise NotFoundError("Household not found")

    result = await db.execute(select(Household).where(Household.id == household_id))
    household = result.scalar_one_or_none()
    if household is None:
        raise NotFoundError("Household not found")
    return household


def require_admin(membership: HouseholdMembership) -> None:
    if membership.role not in _ADMIN_ROLES:
        raise ForbiddenError("Only the household owner or an admin can perform this action")


async def update_household(
    db: AsyncSession, household_id: uuid.UUID, user_id: uuid.UUID, data: HouseholdUpdate
) -> Household:
    membership = await get_membership(db, household_id, user_id)
    if membership is None:
        raise NotFoundError("Household not found")
    require_admin(membership)

    household = await get_household_for_member(db, household_id, user_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(household, field, value)

    await db.commit()
    await db.refresh(household)
    return household


async def list_members(
    db: AsyncSession, household_id: uuid.UUID, user_id: uuid.UUID
) -> list[HouseholdMembership]:
    membership = await get_membership(db, household_id, user_id)
    if membership is None:
        raise NotFoundError("Household not found")

    result = await db.execute(
        select(HouseholdMembership).where(HouseholdMembership.household_id == household_id)
    )
    return list(result.scalars().all())


async def remove_member(
    db: AsyncSession, household_id: uuid.UUID, requester_id: uuid.UUID, target_user_id: uuid.UUID
) -> None:
    requester_membership = await get_membership(db, household_id, requester_id)
    if requester_membership is None:
        raise NotFoundError("Household not found")

    target_membership = await get_membership(db, household_id, target_user_id)
    if target_membership is None:
        raise NotFoundError("Member not found")

    if target_membership.role == HouseholdRole.owner:
        raise ForbiddenError("The household owner cannot be removed")

    is_self_removal = requester_id == target_user_id
    if not is_self_removal:
        require_admin(requester_membership)

    await db.delete(target_membership)
    await db.commit()

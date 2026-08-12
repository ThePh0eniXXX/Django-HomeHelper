import uuid

from fastapi import APIRouter, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.household import (
    HouseholdCreate,
    HouseholdMemberRead,
    HouseholdRead,
    HouseholdUpdate,
)
from app.schemas.invitation import InvitationCreate, InvitationCreateResponse
from app.services import household_service, invitation_service

router = APIRouter(prefix="/households", tags=["households"])


@router.post("", response_model=HouseholdRead, status_code=status.HTTP_201_CREATED)
async def create_household(
    data: HouseholdCreate, current_user: CurrentUser, db: DbSession
) -> HouseholdRead:
    household = await household_service.create_household(db, current_user, data)
    return HouseholdRead.model_validate(household)


@router.get("", response_model=list[HouseholdRead])
async def list_my_households(current_user: CurrentUser, db: DbSession) -> list[HouseholdRead]:
    households = await household_service.list_households_for_user(db, current_user.id)
    return [HouseholdRead.model_validate(h) for h in households]


@router.get("/{household_id}", response_model=HouseholdRead)
async def get_household(
    household_id: uuid.UUID, current_user: CurrentUser, db: DbSession
) -> HouseholdRead:
    household = await household_service.get_household_for_member(db, household_id, current_user.id)
    return HouseholdRead.model_validate(household)


@router.patch("/{household_id}", response_model=HouseholdRead)
async def update_household(
    household_id: uuid.UUID, data: HouseholdUpdate, current_user: CurrentUser, db: DbSession
) -> HouseholdRead:
    household = await household_service.update_household(db, household_id, current_user.id, data)
    return HouseholdRead.model_validate(household)


@router.get("/{household_id}/members", response_model=list[HouseholdMemberRead])
async def list_members(
    household_id: uuid.UUID, current_user: CurrentUser, db: DbSession
) -> list[HouseholdMemberRead]:
    memberships = await household_service.list_members(db, household_id, current_user.id)
    return [
        HouseholdMemberRead(
            user_id=m.user_id,
            display_name=m.user.display_name,
            email=m.user.email,
            role=m.role,
            joined_at=m.joined_at,
        )
        for m in memberships
    ]


@router.delete("/{household_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(
    household_id: uuid.UUID, user_id: uuid.UUID, current_user: CurrentUser, db: DbSession
) -> None:
    await household_service.remove_member(db, household_id, current_user.id, user_id)


@router.post(
    "/{household_id}/invitations",
    response_model=InvitationCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_invitation(
    household_id: uuid.UUID, data: InvitationCreate, current_user: CurrentUser, db: DbSession
) -> InvitationCreateResponse:
    invitation, raw_token = await invitation_service.create_invitation(
        db, household_id, current_user.id, data
    )
    return InvitationCreateResponse(
        id=invitation.id, token=raw_token, role=invitation.role, expires_at=invitation.expires_at
    )

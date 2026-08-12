from fastapi import APIRouter, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.invitation import HouseholdMembershipRead
from app.services import invitation_service

router = APIRouter(prefix="/invitations", tags=["invitations"])


@router.post(
    "/{token}/accept", response_model=HouseholdMembershipRead, status_code=status.HTTP_201_CREATED
)
async def accept_invitation(
    token: str, current_user: CurrentUser, db: DbSession
) -> HouseholdMembershipRead:
    membership = await invitation_service.accept_invitation(db, token, current_user)
    return HouseholdMembershipRead.model_validate(membership)

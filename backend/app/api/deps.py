from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import FirebaseIdentity, get_current_identity
from app.db.session import get_db
from app.models.user import User
from app.services.user_service import get_or_create_user

DbSession = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(
    identity: Annotated[FirebaseIdentity, Depends(get_current_identity)],
    db: DbSession,
) -> User:
    """The user is always derived from the verified token — a request body or
    query string is never allowed to say who it is."""
    return await get_or_create_user(db, identity)


CurrentUser = Annotated[User, Depends(get_current_user)]

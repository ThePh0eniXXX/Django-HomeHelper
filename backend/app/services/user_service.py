from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import FirebaseIdentity
from app.models.user import User


async def get_or_create_user(db: AsyncSession, identity: FirebaseIdentity) -> User:
    """The only place a User row is created. Called once per authenticated
    request via the auth dependency, so 'first request with a valid token
    creates the user' falls out naturally rather than needing a separate
    registration endpoint."""

    result = await db.execute(select(User).where(User.firebase_uid == identity.uid))
    user = result.scalar_one_or_none()

    now = datetime.now(UTC)

    if user is None:
        user = User(
            firebase_uid=identity.uid,
            email=identity.email,
            display_name=identity.display_name,
            last_seen_at=now,
        )
        db.add(user)
    else:
        user.email = identity.email
        user.display_name = identity.display_name
        user.last_seen_at = now

    await db.commit()
    await db.refresh(user)
    return user

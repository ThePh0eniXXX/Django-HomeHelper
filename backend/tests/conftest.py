import os
from collections.abc import AsyncGenerator

# Point at a dedicated test database before any app module (and therefore
# get_settings(), which is lru_cache'd) gets imported.
os.environ.setdefault(
    "DATABASE_URL", "postgresql+asyncpg://homehelper:homehelper@localhost:5432/homehelper_test"
)

import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy.ext.asyncio import (  # noqa: E402
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.security import FirebaseIdentity, get_current_identity  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import get_db  # noqa: E402
from app.main import app  # noqa: E402

settings = get_settings()


@pytest_asyncio.fixture
async def db_engine() -> AsyncGenerator[AsyncEngine, None]:
    # A fresh engine per test, not a module-level singleton: asyncpg
    # connections are bound to the event loop they were opened on, and
    # pytest-asyncio gives each test function its own loop. NullPool means
    # every checkout opens a brand new connection on the current loop.
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


class FakeIdentityProvider:
    """Stands in for Firebase's verify_id_token so tests never make a real
    network call and can freely switch which user is 'logged in'."""

    def __init__(self) -> None:
        self.current: FirebaseIdentity | None = None

    def as_user(self, uid: str, email: str | None = None, display_name: str | None = None) -> None:
        self.current = FirebaseIdentity(
            uid=uid, email=email, display_name=display_name, email_verified=True
        )


@pytest_asyncio.fixture
async def identity_provider() -> AsyncGenerator[FakeIdentityProvider, None]:
    provider = FakeIdentityProvider()

    async def _override() -> FirebaseIdentity:
        if provider.current is None:
            raise RuntimeError("call identity_provider.as_user(...) before making a request")
        return provider.current

    app.dependency_overrides[get_current_identity] = _override
    yield provider
    app.dependency_overrides.pop(get_current_identity, None)


@pytest_asyncio.fixture
async def client(
    db_engine: AsyncEngine, identity_provider: FakeIdentityProvider
) -> AsyncGenerator[AsyncClient, None]:
    session_factory = async_sessionmaker(db_engine, expire_on_commit=False)

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.pop(get_db, None)

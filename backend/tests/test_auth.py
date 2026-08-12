from httpx import ASGITransport, AsyncClient

from app.main import app
from tests.conftest import FakeIdentityProvider


async def test_first_login_creates_user(
    client: AsyncClient, identity_provider: FakeIdentityProvider
) -> None:
    identity_provider.as_user(uid="fb-uid-1", email="alice@example.com", display_name="Alice")

    response = await client.get("/api/v1/auth/me")

    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "alice@example.com"
    assert body["display_name"] == "Alice"


async def test_repeat_login_does_not_duplicate_user(
    client: AsyncClient, identity_provider: FakeIdentityProvider
) -> None:
    identity_provider.as_user(uid="fb-uid-1", email="alice@example.com", display_name="Alice")

    first = await client.get("/api/v1/auth/me")
    second = await client.get("/api/v1/auth/me")

    assert first.json()["id"] == second.json()["id"]


async def test_missing_token_is_rejected() -> None:
    # Deliberately bypasses the client/identity_provider fixtures so the real
    # get_current_identity dependency runs — no Authorization header at all
    # must be rejected before any handler code executes.
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/api/v1/auth/me")

    assert response.status_code == 401

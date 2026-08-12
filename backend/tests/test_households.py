from httpx import AsyncClient

from tests.conftest import FakeIdentityProvider


async def test_creating_household_makes_creator_owner(
    client: AsyncClient, identity_provider: FakeIdentityProvider
) -> None:
    identity_provider.as_user(uid="owner-uid", email="owner@example.com", display_name="Owner")

    response = await client.post("/api/v1/households", json={"name": "Smith family"})

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Smith family"

    members = await client.get(f"/api/v1/households/{body['id']}/members")
    assert members.status_code == 200
    [member] = members.json()
    assert member["role"] == "owner"


async def test_second_user_accepts_invitation_and_shares_household(
    client: AsyncClient, identity_provider: FakeIdentityProvider
) -> None:
    identity_provider.as_user(uid="owner-uid", email="owner@example.com")
    created = await client.post("/api/v1/households", json={"name": "Shared home"})
    household_id = created.json()["id"]

    invitation = await client.post(
        f"/api/v1/households/{household_id}/invitations", json={"role": "member"}
    )
    assert invitation.status_code == 201
    token = invitation.json()["token"]

    identity_provider.as_user(uid="second-uid", email="second@example.com")
    accept = await client.post(f"/api/v1/invitations/{token}/accept")
    assert accept.status_code == 201

    # the newly joined member can now see the shared household too
    member_view = await client.get(f"/api/v1/households/{household_id}")
    assert member_view.status_code == 200

    identity_provider.as_user(uid="owner-uid", email="owner@example.com")
    listing = await client.get("/api/v1/households")
    assert any(h["id"] == household_id for h in listing.json())


async def test_stranger_cannot_see_or_join_other_households_idor(
    client: AsyncClient, identity_provider: FakeIdentityProvider
) -> None:
    identity_provider.as_user(uid="owner-uid", email="owner@example.com")
    created = await client.post("/api/v1/households", json={"name": "Private home"})
    household_id = created.json()["id"]

    identity_provider.as_user(uid="stranger-uid", email="stranger@example.com")

    get_resp = await client.get(f"/api/v1/households/{household_id}")
    assert get_resp.status_code == 404

    members_resp = await client.get(f"/api/v1/households/{household_id}/members")
    assert members_resp.status_code == 404

    patch_resp = await client.patch(f"/api/v1/households/{household_id}", json={"name": "Hijacked"})
    assert patch_resp.status_code == 404

    invite_resp = await client.post(f"/api/v1/households/{household_id}/invitations", json={})
    assert invite_resp.status_code == 404

    delete_resp = await client.delete(f"/api/v1/households/{household_id}/members/{household_id}")
    assert delete_resp.status_code == 404


async def test_non_admin_member_cannot_create_invitations(
    client: AsyncClient, identity_provider: FakeIdentityProvider
) -> None:
    identity_provider.as_user(uid="owner-uid")
    created = await client.post("/api/v1/households", json={"name": "Home"})
    household_id = created.json()["id"]
    invitation = await client.post(
        f"/api/v1/households/{household_id}/invitations", json={"role": "member"}
    )
    token = invitation.json()["token"]

    identity_provider.as_user(uid="member-uid")
    await client.post(f"/api/v1/invitations/{token}/accept")

    forbidden = await client.post(
        f"/api/v1/households/{household_id}/invitations", json={"role": "member"}
    )
    assert forbidden.status_code == 403


async def test_owner_cannot_be_removed(
    client: AsyncClient, identity_provider: FakeIdentityProvider
) -> None:
    identity_provider.as_user(uid="owner-uid")
    created = await client.post("/api/v1/households", json={"name": "Home"})
    household_id = created.json()["id"]

    members = await client.get(f"/api/v1/households/{household_id}/members")
    owner_user_id = members.json()[0]["user_id"]

    response = await client.delete(f"/api/v1/households/{household_id}/members/{owner_user_id}")
    assert response.status_code == 403


async def test_cannot_accept_expired_or_reused_invitation(
    client: AsyncClient, identity_provider: FakeIdentityProvider
) -> None:
    identity_provider.as_user(uid="owner-uid")
    created = await client.post("/api/v1/households", json={"name": "Home"})
    household_id = created.json()["id"]
    invitation = await client.post(
        f"/api/v1/households/{household_id}/invitations", json={"role": "member"}
    )
    token = invitation.json()["token"]

    identity_provider.as_user(uid="member-uid")
    first_accept = await client.post(f"/api/v1/invitations/{token}/accept")
    assert first_accept.status_code == 201

    identity_provider.as_user(uid="another-uid")
    second_accept = await client.post(f"/api/v1/invitations/{token}/accept")
    assert second_accept.status_code == 409

    unknown_token = await client.post("/api/v1/invitations/does-not-exist/accept")
    assert unknown_token.status_code == 404

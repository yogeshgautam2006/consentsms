import pytest
from datetime import datetime, timezone, timedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.device import Device
from app.models.enrollment import EnrollmentToken
from app.security.tokens import hash_pairing_code
from app.security.rate_limiter import auth_rate_limiter, pairing_create_rate_limiter, pairing_complete_rate_limiter


@pytest.fixture(autouse=True)
def reset_rate_limiters():
    auth_rate_limiter.reset()
    pairing_create_rate_limiter.reset()
    pairing_complete_rate_limiter.reset()
    yield
    auth_rate_limiter.reset()
    pairing_create_rate_limiter.reset()
    pairing_complete_rate_limiter.reset()


@pytest.mark.asyncio
async def test_auth_rate_limiting(client: AsyncClient):
    # Test rate limit on /api/v1/auth/login (limit is 15 requests per 60s)
    login_payload = {"email": "ratelimit@example.com", "password": "WrongPassword123!"}
    
    responses = []
    for _ in range(16):
        resp = await client.post("/api/v1/auth/login", json=login_payload)
        responses.append(resp.status_code)
    
    assert 429 in responses
    assert responses[-1] == 429


@pytest.mark.asyncio
async def test_pairing_create_rate_limiting(client: AsyncClient, user_token: str):
    # Test rate limit on /api/v1/enrollment/create (limit is 10 per 60s)
    headers = {"Authorization": f"Bearer {user_token}"}
    responses = []
    for _ in range(11):
        resp = await client.post("/api/v1/enrollment/create", headers=headers)
        responses.append(resp.status_code)
    
    assert 429 in responses
    assert responses[-1] == 429


@pytest.mark.asyncio
async def test_pairing_complete_rate_limiting(client: AsyncClient):
    # Test rate limit on /api/v1/enrollment/complete (limit is 10 per 60s)
    payload = {
        "enrollment_code": "999999",
        "device_name": "Brute Force Device",
        "device_identifier": "brute_force_hw_01"
    }
    responses = []
    for _ in range(11):
        resp = await client.post("/api/v1/enrollment/complete", json=payload)
        responses.append(resp.status_code)
    
    assert 429 in responses
    assert responses[-1] == 429


@pytest.mark.asyncio
async def test_pairing_code_hashed_in_db(client: AsyncClient, user_token: str, db_session: AsyncSession):
    # Verify code is hashed in database and plaintext is not stored
    headers = {"Authorization": f"Bearer {user_token}"}
    resp = await client.post("/api/v1/enrollment/create", headers=headers)
    assert resp.status_code == 201
    code = resp.json()["enrollment_code"]
    
    # Query database directly
    stmt = select(EnrollmentToken).where(EnrollmentToken.code_hash == hash_pairing_code(code))
    result = await db_session.execute(stmt)
    token_entry = result.scalar_one_or_none()
    
    assert token_entry is not None
    assert token_entry.code_hash == hash_pairing_code(code)
    assert not hasattr(token_entry, "code")


@pytest.mark.asyncio
async def test_pairing_code_expiration(client: AsyncClient, user_token: str, db_session: AsyncSession):
    headers = {"Authorization": f"Bearer {user_token}"}
    resp = await client.post("/api/v1/enrollment/create", headers=headers)
    assert resp.status_code == 201
    code = resp.json()["enrollment_code"]
    
    # Manually expire the token in DB
    stmt = select(EnrollmentToken).where(EnrollmentToken.code_hash == hash_pairing_code(code))
    result = await db_session.execute(stmt)
    token_entry = result.scalar_one()
    token_entry.expires_at = datetime.now(timezone.utc) - timedelta(minutes=10)
    await db_session.commit()
    
    # Attempt enrollment
    comp_resp = await client.post("/api/v1/enrollment/complete", json={
        "enrollment_code": code,
        "device_name": "Late Phone",
        "device_identifier": "late_phone_hw_01"
    })
    assert comp_resp.status_code == 400
    assert "expired" in comp_resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_device_revocation_invalidates_token(client: AsyncClient, test_device: tuple[Device, str], user_token: str):
    device, dev_token = test_device
    dev_headers = {"X-Device-Token": dev_token}
    user_headers = {"Authorization": f"Bearer {user_token}"}
    
    # 1. Device can upload SMS initially
    event_payload = {
        "external_message_id": "test_msg_rev_01",
        "sender": "+1112223333",
        "body": "Valid before revocation",
        "received_at": datetime.now(timezone.utc).isoformat()
    }
    r1 = await client.post("/api/v1/sms/events", headers=dev_headers, json=event_payload)
    assert r1.status_code == 200
    assert r1.json()["accepted"] is True
    
    # 2. Dashboard revokes device
    del_resp = await client.delete(f"/api/v1/devices/{device.id}", headers=user_headers)
    assert del_resp.status_code == 204
    
    # 3. Subsequent SMS upload must return HTTP 401 Unauthorized
    r2 = await client.post("/api/v1/sms/events", headers=dev_headers, json=event_payload)
    assert r2.status_code == 401


@pytest.mark.asyncio
async def test_cross_user_isolation(client: AsyncClient, user_token: str, second_user_and_device: tuple):
    user_b, token_b, device_b, _ = second_user_and_device
    user_a_headers = {"Authorization": f"Bearer {user_token}"}
    
    # User A tries to view User B's device messages
    r_msg = await client.get(f"/api/v1/devices/{device_b.id}/messages", headers=user_a_headers)
    assert r_msg.status_code == 404
    
    # User A tries to toggle User B's sync status
    r_toggle = await client.post(
        f"/api/v1/devices/{device_b.id}/sync-status",
        headers=user_a_headers,
        json={"sync_enabled": False}
    )
    assert r_toggle.status_code in (403, 404)
    
    # User A tries to delete User B's device
    r_del = await client.delete(f"/api/v1/devices/{device_b.id}", headers=user_a_headers)
    assert r_del.status_code in (403, 404)

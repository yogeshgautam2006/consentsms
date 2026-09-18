from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.device import Device
from app.models.enrollment import EnrollmentToken
from app.models.user import User


@pytest.mark.asyncio
async def test_enrollment_full_lifecycle(client: AsyncClient, user_token: str):
    user_headers = {"Authorization": f"Bearer {user_token}"}

    # 1. Enrollment Creation (Authenticated User)
    create_resp = await client.post("/api/v1/enrollment/create", headers=user_headers)
    assert create_resp.status_code == 201
    data = create_resp.json()
    assert "enrollment_code" in data
    assert "expires_at" in data
    assert data["expires_in_seconds"] == 600
    code = data["enrollment_code"]

    # 2. Complete Enrollment (Device Submits Code)
    complete_resp = await client.post(
        "/api/v1/enrollment/complete",
        json={
            "enrollment_code": code,
            "device_name": "Google Pixel 8",
            "device_identifier": "pixel8_hw_id_unique_101",
            "platform": "Android 14",
            "app_version": "1.1.0"
        }
    )
    assert complete_resp.status_code == 200
    enroll_data = complete_resp.json()
    assert "device_id" in enroll_data
    assert "device_token" in enroll_data
    assert enroll_data["device_name"] == "Google Pixel 8"
    assert enroll_data["sync_enabled"] is True
    device_id = enroll_data["device_id"]
    device_token = enroll_data["device_token"]

    # 3. Single-Use Behavior (Re-using same code must fail)
    reuse_resp = await client.post(
        "/api/v1/enrollment/complete",
        json={
            "enrollment_code": code,
            "device_name": "Another Device",
            "device_identifier": "another_hw_id",
            "platform": "Android 14",
            "app_version": "1.1.0"
        }
    )
    assert reuse_resp.status_code == 400
    assert "already been used" in reuse_resp.json()["detail"].lower()

    # 4. Device Credential Authentication (Device calls heartbeat using device token)
    hb_resp = await client.post(
        f"/api/v1/devices/{device_id}/heartbeat",
        headers={"X-Device-Token": device_token}
    )
    assert hb_resp.status_code == 200
    assert hb_resp.json()["status"] == "ONLINE"

    # 5. Device updates sync status using device token
    sync_resp = await client.post(
        f"/api/v1/devices/{device_id}/sync-status",
        headers={"X-Device-Token": device_token},
        json={"sync_enabled": False}
    )
    assert sync_resp.status_code == 200
    assert sync_resp.json()["sync_enabled"] is False

    # 6. Device Revocation from Device itself
    revoke_resp = await client.post(
        f"/api/v1/devices/{device_id}/revoke",
        headers={"X-Device-Token": device_token}
    )
    assert revoke_resp.status_code == 204

    # 7. Invalidation check: Revoked device token can no longer authenticate
    post_revoke_hb = await client.post(
        f"/api/v1/devices/{device_id}/heartbeat",
        headers={"X-Device-Token": device_token}
    )
    assert post_revoke_hb.status_code == 401


@pytest.mark.asyncio
async def test_enrollment_expiration(client: AsyncClient, user_token: str, db_session: AsyncSession):
    user_headers = {"Authorization": f"Bearer {user_token}"}

    # Create code
    res = await client.post("/api/v1/enrollment/create", headers=user_headers)
    assert res.status_code == 201
    code = res.json()["enrollment_code"]

    from app.security.tokens import hash_pairing_code
    code_h = hash_pairing_code(code)
    # Manually expire the token in database
    stmt = select(EnrollmentToken).where(EnrollmentToken.code_hash == code_h)
    token_record = (await db_session.execute(stmt)).scalar_one()
    token_record.expires_at = datetime.now(timezone.utc) - timedelta(seconds=10)
    await db_session.commit()

    # Attempt to complete with expired code
    complete_resp = await client.post(
        "/api/v1/enrollment/complete",
        json={
            "enrollment_code": code,
            "device_name": "Late Phone",
            "device_identifier": "hw_late_01",
            "platform": "Android 14",
            "app_version": "1.0.0"
        }
    )
    assert complete_resp.status_code == 400
    assert "expired" in complete_resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_invalid_enrollment_code(client: AsyncClient):
    resp = await client.post(
        "/api/v1/enrollment/complete",
        json={
            "enrollment_code": "999999",
            "device_name": "Unknown Phone",
            "device_identifier": "hw_invalid_01",
            "platform": "Android 14",
            "app_version": "1.0.0"
        }
    )
    assert resp.status_code == 400
    assert "invalid" in resp.json()["detail"].lower()

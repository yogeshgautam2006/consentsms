from datetime import datetime, timezone
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.device import Device
from app.models.sms import SMSMessage
from app.models.user import User
from app.security.passwords import hash_password
from app.security.tokens import create_access_token, generate_device_token, hash_device_token


@pytest.mark.asyncio
async def test_user_ownership_isolation(
    client: AsyncClient,
    user_token: str,
    second_user_and_device: tuple[User, str, Device, str]
):
    _, _, device_b, _ = second_user_and_device
    user_a_headers = {"Authorization": f"Bearer {user_token}"}

    # 1. User A tries to view User B's device
    resp = await client.get(f"/api/v1/devices/{device_b.id}", headers=user_a_headers)
    assert resp.status_code == 404

    # 2. User A tries to view User B's messages
    resp = await client.get(f"/api/v1/devices/{device_b.id}/messages", headers=user_a_headers)
    assert resp.status_code == 404

    # 3. User A tries to change User B's sync status
    resp = await client.post(
        f"/api/v1/devices/{device_b.id}/sync-status",
        headers=user_a_headers,
        json={"sync_enabled": False}
    )
    assert resp.status_code == 403

    # 4. User A tries to revoke User B's device
    resp = await client.delete(f"/api/v1/devices/{device_b.id}", headers=user_a_headers)
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_device_token_isolation(
    client: AsyncClient,
    test_device: tuple[Device, str],
    second_user_and_device: tuple[User, str, Device, str]
):
    _, dev_token_a = test_device
    _, _, device_b, _ = second_user_and_device

    # Device A token attempts to send heartbeat for Device B
    resp = await client.post(
        f"/api/v1/devices/{device_b.id}/heartbeat",
        headers={"X-Device-Token": dev_token_a}
    )
    assert resp.status_code == 403

    # Device A token attempts to modify sync-status for Device B
    resp = await client.post(
        f"/api/v1/devices/{device_b.id}/sync-status",
        headers={"X-Device-Token": dev_token_a},
        json={"sync_enabled": False}
    )
    assert resp.status_code == 403

    # Device A token attempts to revoke Device B
    resp = await client.post(
        f"/api/v1/devices/{device_b.id}/revoke",
        headers={"X-Device-Token": dev_token_a}
    )
    assert resp.status_code == 403

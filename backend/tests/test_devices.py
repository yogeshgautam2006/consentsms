import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_device_lifecycle(client: AsyncClient, user_token: str):
    headers = {"Authorization": f"Bearer {user_token}"}

    # Register Device
    reg_resp = await client.post(
        "/api/v1/devices/register",
        headers=headers,
        json={
            "device_name": "Pixel 8 Pro",
            "device_identifier": "pixel8_hardware_id_999",
            "platform": "Android 14",
            "app_version": "1.2.0"
        }
    )
    assert reg_resp.status_code == 201
    dev_data = reg_resp.json()
    assert "device_id" in dev_data
    assert "device_token" in dev_data
    device_id = dev_data["device_id"]
    device_token = dev_data["device_token"]

    # Heartbeat using device token
    hb_resp = await client.post(
        f"/api/v1/devices/{device_id}/heartbeat",
        headers={"X-Device-Token": device_token}
    )
    assert hb_resp.status_code == 200
    assert hb_resp.json()["status"] == "ONLINE"

    # List Devices
    list_resp = await client.get("/api/v1/devices", headers=headers)
    assert list_resp.status_code == 200
    devices = list_resp.json()
    assert len(devices) >= 1

    # Toggle Sync Status
    sync_resp = await client.post(
        f"/api/v1/devices/{device_id}/sync-status",
        headers=headers,
        json={"sync_enabled": False}
    )
    assert sync_resp.status_code == 200
    assert sync_resp.json()["sync_enabled"] is False

    # Revoke Device
    del_resp = await client.delete(f"/api/v1/devices/{device_id}", headers=headers)
    assert del_resp.status_code == 204

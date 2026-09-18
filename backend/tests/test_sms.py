from datetime import datetime, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.device import Device
from app.services.retention_service import cleanup_expired_messages


@pytest.mark.asyncio
async def test_sms_ingestion_and_deduplication(
    client: AsyncClient,
    test_device: tuple[Device, str],
    user_token: str
):
    device, dev_token = test_device
    dev_headers = {"X-Device-Token": dev_token}
    user_headers = {"Authorization": f"Bearer {user_token}"}

    event_payload = {
        "external_message_id": "msg_ext_001",
        "sender": "+919876543210",
        "body": "Verification code: 849201",
        "received_at": datetime.now(timezone.utc).isoformat()
    }

    # 1. Ingest Event
    resp1 = await client.post("/api/v1/sms/events", headers=dev_headers, json=event_payload)
    assert resp1.status_code == 200
    ack1 = resp1.json()
    assert ack1["accepted"] is True
    assert ack1["duplicate"] is False
    assert "message_id" in ack1
    msg_id = ack1["message_id"]

    # 2. Duplicate Event Submission
    resp2 = await client.post("/api/v1/sms/events", headers=dev_headers, json=event_payload)
    assert resp2.status_code == 200
    ack2 = resp2.json()
    assert ack2["accepted"] is True
    assert ack2["duplicate"] is True
    assert ack2["message_id"] == msg_id

    # 3. Retrieve Messages via Dashboard API
    list_resp = await client.get(
        f"/api/v1/devices/{device.id}/messages",
        headers=user_headers
    )
    assert list_resp.status_code == 200
    m_data = list_resp.json()
    assert m_data["total"] == 1
    assert m_data["items"][0]["body"] == "Verification code: 849201"

    # 4. Search Filter
    filter_resp = await client.get(
        f"/api/v1/devices/{device.id}/messages?query=849201",
        headers=user_headers
    )
    assert filter_resp.status_code == 200
    assert filter_resp.json()["total"] == 1

    # 5. Delete Message
    del_resp = await client.delete(
        f"/api/v1/devices/{device.id}/messages/{msg_id}",
        headers=user_headers
    )
    assert del_resp.status_code == 204


@pytest.mark.asyncio
async def test_disabled_sync_rejection(
    client: AsyncClient,
    test_device: tuple[Device, str],
    db_session: AsyncSession
):
    device, dev_token = test_device
    device.sync_enabled = False
    await db_session.commit()

    dev_headers = {"X-Device-Token": dev_token}
    event_payload = {
        "external_message_id": "msg_ext_002",
        "sender": "+1234567890",
        "body": "Should be rejected because sync is disabled",
        "received_at": datetime.now(timezone.utc).isoformat()
    }

    resp = await client.post("/api/v1/sms/events", headers=dev_headers, json=event_payload)
    assert resp.status_code == 200
    ack = resp.json()
    assert ack["accepted"] is False
    assert "disabled" in ack["reason"].lower()

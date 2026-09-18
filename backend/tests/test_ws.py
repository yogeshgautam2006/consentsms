import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.device import Device
from app.models.user import User


@pytest.mark.asyncio
async def test_websocket_authorization_rejection(
    client: AsyncClient,
    test_user: User,
    test_device: tuple[Device, str],
    second_user_and_device: tuple[User, str, Device, str]
):
    _, token_b, device_b, _ = second_user_and_device
    device_a, _ = test_device

    # User B attempts to connect to Device A's websocket -> Should be rejected
    # In httpx async client or websocket client, testing query verification
    # We test via the websocket route handler logic:
    from app.main import app
    from fastapi.testclient import TestClient

    # Using synchronous TestClient for websocket test
    with TestClient(app) as test_client:
        # 1. No token -> WS 1008 policy violation
        with pytest.raises(Exception):
            with test_client.websocket_connect(f"/ws/devices/{device_a.id}") as ws:
                pass

        # 2. User B token connecting to Device A -> WS 1008 policy violation (ownership mismatch)
        with pytest.raises(Exception):
            with test_client.websocket_connect(f"/ws/devices/{device_a.id}?token={token_b}") as ws:
                pass

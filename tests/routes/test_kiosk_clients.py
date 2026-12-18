"""Regression tests for clients with a stale/removed speaker name."""
from datetime import datetime
from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.service_container import get_service
from app.main import app, startup_event
from app.speakers.control_clients import ControlClient


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def initialized_app(monkeypatch, tmp_path):
    monkeypatch.setattr("app.config.config.CONFIG_FILE", str(tmp_path / "config.json"))
    await startup_event()


@pytest.mark.asyncio
async def test_clients_page_handles_stale_speaker_name(initialized_app):
    ccs = get_service("control_clients_service")
    ccs._clients["stale-client"] = ControlClient(
        client_id="stale-client",
        client_type="esp32",
        user_name="ESP32 Testbench",
        capabilities=[],
        connected_at=datetime.now(),
        speaker_name="living_room",  # no such speaker in the registry
        config={"wifi": {"password": "must-not-render"}},
    )

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/kiosk/clients", headers={"HX-Request": "true"})

    assert response.status_code == 200
    assert "ESP32 Testbench" in response.text
    assert "must-not-render" not in response.text


@pytest.mark.asyncio
async def test_configure_page_loads_config_for_stale_speaker(initialized_app):
    ccs = get_service("control_clients_service")
    ccs._clients["stale-client"] = ControlClient(
        client_id="stale-client",
        client_type="esp32",
        user_name="ESP32 Testbench",
        capabilities=[],
        connected_at=datetime.now(),
        speaker_name=None,
        config={"client": {"device_id": "living_room"}},
    )

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/kiosk/configure/stale-client", headers={"HX-Request": "true"})

    assert response.status_code == 200
    assert "living_room" in response.text


@pytest.mark.asyncio
async def test_configure_apply_reaches_client_without_speaker_lookup(initialized_app):
    send_callback = AsyncMock()
    ccs = get_service("control_clients_service")
    ccs._clients["stale-client"] = ControlClient(
        client_id="stale-client",
        client_type="esp32",
        user_name="ESP32 Testbench",
        capabilities=[],
        connected_at=datetime.now(),
        speaker_name=None,
        send_callback=send_callback,
        config={"client": {"device_id": "living_room"}},
    )

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/kiosk/configure/stale-client/apply?reboot=true",
            json={"client": {"device_id": "fosi_zd3"}},
        )

    assert response.status_code == 200
    assert "device rebooting" in response.text
    assert [call.args[0]["type"] for call in send_callback.await_args_list] == [
        "config_set",
        "device_reset",
    ]

"""Regression test for /kiosk/clients when a client still names a removed speaker."""
from datetime import datetime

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

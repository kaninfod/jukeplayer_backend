"""ControlClient serialization must not expose device credentials by default."""
from datetime import datetime

from app.speakers.control_clients import ControlClient


def make_client():
    return ControlClient(
        client_id="client-1",
        client_type="esp32",
        user_name="Testbench",
        capabilities=[],
        connected_at=datetime.now(),
        config={"wifi": {"password": "super-secret"}},
    )


def test_to_dict_omits_config_by_default():
    data = make_client().to_dict()

    assert "config" not in data
    assert data["client_id"] == "client-1"


def test_to_dict_can_include_config_explicitly():
    data = make_client().to_dict(include_config=True)

    assert data["config"] == {"wifi": {"password": "super-secret"}}

from datetime import UTC, datetime, timedelta

import pytest

from app.storage import Storage
from app.web import create_app

READING = {
    "soil_moisture": 42.5,
    "temperature": 29.1,
    "humidity": 70.0,
    "pump": "OFF",
    "mode": "AUTO",
    "source": "simulator",
}


class FakeBridge:
    """Replaces the MQTT connection so these tests need no broker."""

    def __init__(self):
        self.connected = True
        self.sent = []

    def send_pump_mode(self, mode):
        self.sent.append(mode)


@pytest.fixture
def storage(tmp_path):
    return Storage(tmp_path / "test.db")


@pytest.fixture
def bridge():
    return FakeBridge()


@pytest.fixture
def client(storage, bridge):
    return create_app(storage, bridge).test_client()


def test_latest_is_empty_before_first_reading(client):
    body = client.get("/api/latest").get_json()
    assert body["reading"] is None
    assert body["online"] is False


def test_latest_returns_newest_reading(client, storage):
    storage.save(READING)
    storage.save({**READING, "soil_moisture": 55.0})
    body = client.get("/api/latest").get_json()
    assert body["reading"]["soil_moisture"] == 55.0
    assert body["online"] is True
    assert body["alert"] is None


def test_dry_soil_raises_alert(client, storage):
    storage.save({**READING, "soil_moisture": 18.0})
    body = client.get("/api/latest").get_json()
    assert body["soil_status"] == "DRY"
    assert "18%" in body["alert"]


def test_device_is_offline_when_reading_is_old(client, storage):
    storage.save(READING, received_at=datetime.now(UTC) - timedelta(minutes=1))
    assert client.get("/api/latest").get_json()["online"] is False


def test_history_is_oldest_first(client, storage):
    for moisture in (10.0, 20.0, 30.0):
        storage.save({**READING, "soil_moisture": moisture})
    assert [r["soil_moisture"] for r in client.get("/api/history").get_json()] == [10, 20, 30]


def test_pump_command_is_sent(client, bridge):
    assert client.post("/api/pump", json={"mode": "ON"}).status_code == 202
    assert bridge.sent == ["ON"]


@pytest.mark.parametrize("body", [{"mode": "FLOOD"}, {}, [], {"mode": ["ON"]}])
def test_invalid_pump_command_is_rejected(client, bridge, body):
    assert client.post("/api/pump", json=body).status_code == 400
    assert bridge.sent == []


def test_broker_down_is_reported(client, bridge):
    bridge.connected = False
    assert client.get("/api/health").status_code == 503
    assert client.post("/api/pump", json={"mode": "ON"}).status_code == 503

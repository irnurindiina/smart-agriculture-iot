import json

import pytest

from app.telemetry import parse_telemetry, soil_status

GOOD = {
    "soil_moisture": 42.5,
    "temperature": 29.1,
    "humidity": 70,
    "pump": "OFF",
    "mode": "AUTO",
    "source": "wokwi",
}


def test_valid_message_is_accepted():
    assert parse_telemetry(json.dumps(GOOD).encode()) == GOOD


@pytest.mark.parametrize(
    "change",
    [
        {"soil_moisture": 140},
        {"soil_moisture": "wet"},
        {"temperature": None},
        {"humidity": float("nan")},
        {"pump": "MAYBE"},
        {"mode": []},
    ],
)
def test_bad_values_are_rejected(change):
    with pytest.raises(ValueError):
        parse_telemetry(json.dumps({**GOOD, **change}).encode())


@pytest.mark.parametrize("payload", [b"not json", b"\xff\xfe", b"[]", b"{}"])
def test_broken_payloads_are_rejected(payload):
    with pytest.raises(ValueError):
        parse_telemetry(payload)


@pytest.mark.parametrize(
    "moisture, expected", [(34.9, "DRY"), (35, "OK"), (80, "OK"), (80.1, "WET")]
)
def test_soil_status_limits(moisture, expected):
    assert soil_status(moisture) == expected

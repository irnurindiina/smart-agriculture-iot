import json

import pytest

from app.telemetry import parse_telemetry
from simulator import Farm, decide_pump


@pytest.mark.parametrize(
    "mode, moisture, pump_on, expected",
    [
        ("AUTO", 20, False, True),  # dry: start
        ("AUTO", 35, True, True),  # between limits: keep running
        ("AUTO", 35, False, False),  # between limits: stay off
        ("AUTO", 45, True, False),  # wet enough: stop
        ("ON", 90, False, True),  # manual wins
        ("OFF", 5, True, False),
    ],
)
def test_pump_decision(mode, moisture, pump_on, expected):
    assert decide_pump(mode, moisture, pump_on) is expected


def test_simulator_message_is_accepted_by_backend():
    farm = Farm()
    for _ in range(200):
        assert parse_telemetry(json.dumps(farm.step()))["source"] == "simulator"

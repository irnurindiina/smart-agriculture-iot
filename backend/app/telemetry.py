"""Rules for sensor messages: is the message valid, and is the soil dry?"""

import json

DRY_BELOW = 35  # percent; the ESP32 starts the pump under this level
WET_ABOVE = 80  # percent

# Allowed range for each number. Temperature and humidity limits come from
# the DHT22 sensor's measuring range.
NUMBER_RANGES = {
    "soil_moisture": (0, 100),
    "temperature": (-40, 80),
    "humidity": (0, 100),
}
CHOICES = {
    "pump": {"ON", "OFF"},
    "mode": {"AUTO", "ON", "OFF"},
    "source": {"wokwi", "esp32", "simulator"},
}


def parse_telemetry(payload):
    """Turn MQTT bytes into a clean dict, or raise ValueError."""
    try:
        data = json.loads(payload)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("payload is not valid JSON") from error
    if not isinstance(data, dict):
        raise ValueError("payload must be a JSON object")

    reading = {}
    for field, (low, high) in NUMBER_RANGES.items():
        value = data.get(field)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{field} must be a number")
        if not low <= value <= high:
            raise ValueError(f"{field} must be between {low} and {high}")
        reading[field] = round(float(value), 1)

    for field, allowed in CHOICES.items():
        value = data.get(field)
        if not isinstance(value, str) or value not in allowed:
            raise ValueError(f"{field} must be one of {sorted(allowed)}")
        reading[field] = value
    return reading


def soil_status(moisture):
    if moisture < DRY_BELOW:
        return "DRY"
    if moisture > WET_ABOVE:
        return "WET"
    return "OK"

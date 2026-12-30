"""Software stand-in for the ESP32. All values are SIMULATED.

Soil dries slowly while the pump is off and gets wetter while it is on.
"""

import json
import os
import random
import time

import paho.mqtt.client as mqtt

PUMP_ON_BELOW = 30  # same limits as firmware/sketch.ino
PUMP_OFF_ABOVE = 45
INTERVAL = 3  # seconds


def decide_pump(mode, moisture, pump_on):
    """Manual modes win. In AUTO, two limits stop the pump switching rapidly."""
    if mode in ("ON", "OFF"):
        return mode == "ON"
    if moisture < PUMP_ON_BELOW:
        return True
    if moisture >= PUMP_OFF_ABOVE:
        return False
    return pump_on


class Farm:
    def __init__(self):
        self.moisture = 38.0
        self.mode = "AUTO"
        self.pump_on = False

    def step(self):
        change = 2.5 if self.pump_on else -1.0
        self.moisture = min(100.0, max(0.0, self.moisture + change + random.uniform(-0.3, 0.3)))
        self.pump_on = decide_pump(self.mode, self.moisture, self.pump_on)
        return {
            "soil_moisture": round(self.moisture, 1),
            "temperature": round(random.uniform(29, 31), 1),
            "humidity": round(random.uniform(68, 74), 1),
            "pump": "ON" if self.pump_on else "OFF",
            "mode": self.mode,
            "source": "simulator",
        }


def main():
    base = f"smartagri/{os.environ['FARM_ID']}"
    farm = Farm()

    def on_connect(client, userdata, flags, reason_code, properties):
        print("Connected:", reason_code)
        client.subscribe(f"{base}/pump/set")

    def on_message(client, userdata, message):
        try:
            mode = json.loads(message.payload)["mode"]
        except (ValueError, KeyError, TypeError):
            return
        if mode in ("AUTO", "ON", "OFF"):
            farm.mode = mode
            print("Pump mode set to", mode)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect_async(os.environ.get("MQTT_HOST", "localhost"), 1883)
    client.loop_start()

    while True:
        client.publish(f"{base}/telemetry", json.dumps(farm.step()))
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()

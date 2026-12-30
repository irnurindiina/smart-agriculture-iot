"""Connects to the MQTT broker: receives readings, sends pump commands."""

import json
import logging

import paho.mqtt.client as mqtt

from .telemetry import parse_telemetry

log = logging.getLogger(__name__)


class MqttBridge:
    def __init__(self, host, farm_id, storage):
        self.host = host
        self.telemetry_topic = f"smartagri/{farm_id}/telemetry"
        self.command_topic = f"smartagri/{farm_id}/pump/set"
        self.storage = storage
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message

    def start(self):
        # connect_async + loop_start: runs in the background and reconnects by itself.
        self.client.connect_async(self.host, 1883)
        self.client.loop_start()

    @property
    def connected(self):
        return self.client.is_connected()

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        log.info("MQTT connected: %s", reason_code)
        # Subscribing here means we subscribe again after every reconnect.
        client.subscribe(self.telemetry_topic)

    def _on_message(self, client, userdata, message):
        try:
            reading = parse_telemetry(message.payload)
        except ValueError as error:
            log.warning("Ignored bad message on %s: %s", message.topic, error)
            return
        self.storage.save(reading)

    def send_pump_mode(self, mode):
        self.client.publish(self.command_topic, json.dumps({"mode": mode}), qos=1)

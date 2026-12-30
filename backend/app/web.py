"""HTTP API and dashboard page."""

from datetime import UTC, datetime

from flask import Flask, jsonify, request

from .telemetry import DRY_BELOW, soil_status

OFFLINE_AFTER = 15  # seconds without a reading; the device sends one every 3 seconds
PUMP_MODES = {"AUTO", "ON", "OFF"}


def create_app(storage, bridge):
    app = Flask(__name__, static_url_path="/static")

    @app.get("/")
    def dashboard():
        return app.send_static_file("index.html")

    @app.get("/api/health")
    def health():
        ok = bridge.connected
        return jsonify(status="ok" if ok else "error", mqtt_connected=ok), 200 if ok else 503

    @app.get("/api/latest")
    def latest():
        reading = storage.latest()
        if reading is None:
            return jsonify(reading=None, online=False, soil_status=None, alert=None)

        age = (datetime.now(UTC) - datetime.fromisoformat(reading["received_at"])).total_seconds()
        status = soil_status(reading["soil_moisture"])
        alert = None
        if status == "DRY":
            alert = f"Soil moisture is {reading['soil_moisture']:g}%, below the {DRY_BELOW}% limit."
        return jsonify(
            reading=reading, online=age <= OFFLINE_AFTER, soil_status=status, alert=alert
        )

    @app.get("/api/history")
    def history():
        return jsonify(storage.recent(60))

    @app.post("/api/pump")
    def pump():
        body = request.get_json(silent=True)
        mode = body.get("mode") if isinstance(body, dict) else None
        if not isinstance(mode, str) or mode not in PUMP_MODES:
            return jsonify(error="mode must be AUTO, ON or OFF"), 400
        if not bridge.connected:
            return jsonify(error="MQTT broker is not connected"), 503
        bridge.send_pump_mode(mode)
        # 202 Accepted: the command was sent. The device confirms it in its next reading.
        return jsonify(sent=mode), 202

    return app

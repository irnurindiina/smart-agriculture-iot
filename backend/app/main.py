"""Starts the backend: python -m app.main"""

import logging
import os

from waitress import serve

from .mqtt_bridge import MqttBridge
from .storage import Storage
from .web import create_app


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    storage = Storage(os.environ.get("DATABASE_PATH", "readings.db"))
    bridge = MqttBridge(
        host=os.environ.get("MQTT_HOST", "localhost"),
        farm_id=os.environ["FARM_ID"],
        storage=storage,
    )
    bridge.start()
    serve(create_app(storage, bridge), host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()

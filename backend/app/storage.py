"""Saves readings in a SQLite file."""

import sqlite3
from contextlib import closing
from datetime import UTC, datetime

COLUMNS = ("received_at", "soil_moisture", "temperature", "humidity", "pump", "mode", "source")


class Storage:
    def __init__(self, path):
        self.path = path
        with closing(self._connect()) as db, db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS readings (
                    id INTEGER PRIMARY KEY,
                    received_at TEXT NOT NULL,
                    soil_moisture REAL NOT NULL,
                    temperature REAL NOT NULL,
                    humidity REAL NOT NULL,
                    pump TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    source TEXT NOT NULL
                )"""
            )

    def _connect(self):
        # A new connection each time keeps the MQTT thread and web threads apart.
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        return db

    def save(self, reading, received_at=None):
        received_at = received_at or datetime.now(UTC)
        row = {**reading, "received_at": received_at.isoformat(timespec="seconds")}
        with closing(self._connect()) as db, db:
            db.execute(
                f"INSERT INTO readings ({', '.join(COLUMNS)}) "
                f"VALUES ({', '.join(':' + c for c in COLUMNS)})",
                row,
            )

    def recent(self, limit):
        """Return the newest readings, oldest first (ready for a chart)."""
        with closing(self._connect()) as db:
            rows = db.execute(
                f"SELECT {', '.join(COLUMNS)} FROM readings ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(row) for row in reversed(rows)]

    def latest(self):
        rows = self.recent(1)
        return rows[0] if rows else None

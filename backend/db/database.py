"""Small SQLite repository for M0 telemetry and audit data."""

from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any, Dict, Iterable, Iterator, List, Optional

from backend.models.messages import ImageMetadata, SensorReading


SCHEMA = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS sensor_readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id TEXT NOT NULL,
    sensor TEXT NOT NULL,
    raw_value REAL,
    calibrated_value REAL,
    unit TEXT,
    quality TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    received_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_sensor_readings_latest
ON sensor_readings(device_id, sensor, recorded_at DESC);

CREATE TABLE IF NOT EXISTS device_statuses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    received_at TEXT NOT NULL,
    payload TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS images (
    image_id TEXT PRIMARY KEY,
    device_id TEXT NOT NULL,
    captured_at TEXT NOT NULL,
    received_at TEXT NOT NULL,
    content_type TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    path TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS action_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action_id TEXT NOT NULL,
    device_id TEXT NOT NULL,
    action_type TEXT NOT NULL,
    status TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    received_at TEXT NOT NULL,
    payload TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_action_results_action_id
ON action_results(action_id, recorded_at DESC);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    level TEXT NOT NULL,
    category TEXT NOT NULL,
    message TEXT NOT NULL,
    payload TEXT,
    created_at TEXT NOT NULL
);
"""


def _isoformat(value: datetime) -> str:
    """Serialize a datetime in UTC."""

    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


class Database:
    """Persist M0 state with short-lived SQLite connections."""

    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """Open a connection configured for dictionary-like rows."""

        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row

        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def initialize(self) -> None:
        """Create the database and all M0 tables if needed."""

        self.path.parent.mkdir(parents=True, exist_ok=True)

        with self.connect() as connection:
            connection.executescript(SCHEMA)

    def is_healthy(self) -> bool:
        """Return whether SQLite answers a trivial query."""

        try:
            with self.connect() as connection:
                row = connection.execute("SELECT 1 AS healthy").fetchone()
        except sqlite3.Error:
            return False

        return row is not None and row["healthy"] == 1

    def insert_sensor_readings(self, readings: Iterable[SensorReading]) -> None:
        """Insert a telemetry batch atomically."""

        rows = []
        for reading in readings:
            row = (
                reading.device_id,
                reading.sensor,
                reading.raw_value,
                reading.calibrated_value,
                reading.unit,
                reading.quality,
                _isoformat(reading.recorded_at),
                _isoformat(reading.received_at),
            )
            rows.append(row)

        with self.connect() as connection:
            connection.executemany(
                """
                INSERT INTO sensor_readings (
                    device_id, sensor, raw_value, calibrated_value, unit,
                    quality, recorded_at, received_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )

    def insert_device_status(self, payload: Dict[str, Any]) -> None:
        """Store one complete device status payload."""

        received_at = _isoformat(datetime.now(timezone.utc))
        serialized = json.dumps(payload, separators=(",", ":"), sort_keys=True)

        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO device_statuses (
                    device_id, recorded_at, received_at, payload
                ) VALUES (?, ?, ?, ?)
                """,
                (
                    payload["device_id"],
                    payload["timestamp"],
                    received_at,
                    serialized,
                ),
            )

    def insert_image(self, image: ImageMetadata) -> None:
        """Store JPEG metadata after the file is durable."""

        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO images (
                    image_id, device_id, captured_at, received_at,
                    content_type, size_bytes, path
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    image.image_id,
                    image.device_id,
                    _isoformat(image.captured_at),
                    _isoformat(image.received_at),
                    image.content_type,
                    image.size_bytes,
                    image.path,
                ),
            )

    def insert_action_result(self, payload: Dict[str, Any]) -> None:
        """Store an actuator acknowledgement."""

        received_at = _isoformat(datetime.now(timezone.utc))
        serialized = json.dumps(payload, separators=(",", ":"), sort_keys=True)

        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO action_results (
                    action_id, device_id, action_type, status,
                    recorded_at, received_at, payload
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload["action_id"],
                    payload["device_id"],
                    payload["action_type"],
                    payload["status"],
                    payload["timestamp"],
                    received_at,
                    serialized,
                ),
            )

    def insert_event(
        self,
        level: str,
        category: str,
        message: str,
        payload: Optional[str] = None,
    ) -> None:
        """Store one operational event."""

        created_at = _isoformat(datetime.now(timezone.utc))

        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO events (level, category, message, payload, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (level, category, message, payload, created_at),
            )

    def latest_sensor_readings(
        self,
        device_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Return the newest value for every device and sensor pair."""

        query = """
            SELECT device_id, sensor, raw_value, calibrated_value, unit,
                   quality, recorded_at, received_at
            FROM sensor_readings
        """
        parameters: tuple = ()
        if device_id is not None:
            query += " WHERE device_id = ?"
            parameters = (device_id,)
        query += " ORDER BY recorded_at DESC, id DESC"

        with self.connect() as connection:
            rows = connection.execute(query, parameters).fetchall()

        latest = {}
        for row in rows:
            key = (row["device_id"], row["sensor"])
            if key not in latest:
                latest[key] = dict(row)

        return list(latest.values())

    def latest_image(self, device_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Return metadata for the newest stored image."""

        query = "SELECT * FROM images"
        parameters: tuple = ()
        if device_id is not None:
            query += " WHERE device_id = ?"
            parameters = (device_id,)
        query += " ORDER BY captured_at DESC LIMIT 1"

        with self.connect() as connection:
            row = connection.execute(query, parameters).fetchone()

        return dict(row) if row is not None else None

    def latest_action_result(self, action_id: str) -> Optional[Dict[str, Any]]:
        """Return the newest acknowledgement for an action."""

        with self.connect() as connection:
            row = connection.execute(
                """
                SELECT payload FROM action_results
                WHERE action_id = ?
                ORDER BY recorded_at DESC, id DESC
                LIMIT 1
                """,
                (action_id,),
            ).fetchone()

        return json.loads(row["payload"]) if row is not None else None


"""MQTT routing tests without a broker."""

from datetime import datetime, timezone
import json

from backend.db.database import Database
from backend.esp.mqtt.client import (
    ACTION_RESULT_TOPIC,
    ENVIRONMENT_TOPIC,
    MqttIngestor,
)
from backend.services.telemetry import TelemetryService


def build_ingestor(tmp_path):
    """Create one initialized MQTT ingestor for direct routing tests."""

    database = Database(tmp_path / "plantai.db")
    database.initialize()
    service = TelemetryService(database)
    ingestor = MqttIngestor(
        database=database,
        service=service,
        host="127.0.0.1",
        port=1883,
        client_id="test-client",
    )

    return database, ingestor


def test_environment_message_is_normalized(tmp_path) -> None:
    database, ingestor = build_ingestor(tmp_path)
    payload = {
        "schema_version": "1.0",
        "device_id": "plantai-esp32-01",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "temperature_c": 22.4,
        "humidity_pct": 61.2,
        "light_raw": 1775,
        "quality": "ok",
    }

    accepted = ingestor.handle_message(ENVIRONMENT_TOPIC, json.dumps(payload).encode())
    readings = database.latest_sensor_readings()

    assert accepted is True
    assert {reading["sensor"] for reading in readings} == {
        "air_temperature",
        "air_humidity",
        "light",
    }


def test_invalid_message_is_rejected_and_audited(tmp_path) -> None:
    database, ingestor = build_ingestor(tmp_path)

    accepted = ingestor.handle_message(ENVIRONMENT_TOPIC, b"{}")

    with database.connect() as connection:
        event = connection.execute("SELECT * FROM events").fetchone()

    assert accepted is False
    assert event["category"] == "mqtt_invalid_payload"
    assert database.latest_sensor_readings() == []


def test_action_result_can_be_queried(tmp_path) -> None:
    database, ingestor = build_ingestor(tmp_path)
    payload = {
        "schema_version": "1.0",
        "device_id": "plantai-esp32-01",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action_id": "pump-test",
        "action_type": "irrigation",
        "status": "executed",
        "actual_duration_ms": 500,
        "requested": {"duration_ms": 500},
        "message": "pump pulse completed",
    }

    accepted = ingestor.handle_message(ACTION_RESULT_TOPIC, json.dumps(payload).encode())
    result = database.latest_action_result("pump-test")

    assert accepted is True
    assert result is not None
    assert result["status"] == "executed"


"""Translate validated protocol messages into normalized records."""

from datetime import datetime, timezone
from typing import List

from backend.db.database import Database
from backend.models.messages import (
    ActionResult,
    DeviceStatus,
    EnvironmentTelemetry,
    SensorReading,
    SubstrateTelemetry,
)


class TelemetryService:
    """Persist validated MQTT messages."""

    def __init__(self, database: Database):
        self.database = database

    def ingest_environment(self, message: EnvironmentTelemetry) -> None:
        """Persist temperature, air humidity, and raw light level."""

        received_at = datetime.now(timezone.utc)
        readings: List[SensorReading] = [
            SensorReading(
                device_id=message.device_id,
                sensor="air_temperature",
                raw_value=None,
                calibrated_value=message.temperature_c,
                unit="degC",
                quality=message.quality,
                recorded_at=message.timestamp,
                received_at=received_at,
            ),
            SensorReading(
                device_id=message.device_id,
                sensor="air_humidity",
                raw_value=None,
                calibrated_value=message.humidity_pct,
                unit="percent",
                quality=message.quality,
                recorded_at=message.timestamp,
                received_at=received_at,
            ),
            SensorReading(
                device_id=message.device_id,
                sensor="light",
                raw_value=message.light_raw,
                calibrated_value=None,
                unit=None,
                quality=message.quality,
                recorded_at=message.timestamp,
                received_at=received_at,
            ),
        ]

        self.database.insert_sensor_readings(readings)

    def ingest_substrate(self, message: SubstrateTelemetry) -> None:
        """Persist raw substrate moisture and reservoir level."""

        received_at = datetime.now(timezone.utc)
        readings: List[SensorReading] = [
            SensorReading(
                device_id=message.device_id,
                sensor="substrate_moisture",
                raw_value=message.substrate_moisture_raw,
                calibrated_value=None,
                unit=None,
                quality=message.quality,
                recorded_at=message.timestamp,
                received_at=received_at,
            ),
            SensorReading(
                device_id=message.device_id,
                sensor="reservoir_level",
                raw_value=message.reservoir_level_raw,
                calibrated_value=None,
                unit=None,
                quality=message.quality,
                recorded_at=message.timestamp,
                received_at=received_at,
            ),
        ]

        self.database.insert_sensor_readings(readings)

    def ingest_status(self, message: DeviceStatus) -> None:
        """Persist one device status."""

        payload = message.model_dump(mode="json")
        self.database.insert_device_status(payload)

    def ingest_action_result(self, message: ActionResult) -> None:
        """Persist one actuator acknowledgement."""

        payload = message.model_dump(mode="json")
        self.database.insert_action_result(payload)


"""Versioned contracts shared by the API, MQTT bridge, and simulator."""

from datetime import datetime, timezone
from typing import Any, Dict, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def utc_now() -> datetime:
    """Return an aware UTC timestamp."""

    return datetime.now(timezone.utc)


class StrictMessage(BaseModel):
    """Reject fields outside the published protocol."""

    model_config = ConfigDict(extra="forbid")


class DeviceMessage(StrictMessage):
    """Common envelope for messages produced by the ESP32."""

    schema_version: Literal["1.0"] = "1.0"
    device_id: str = Field(min_length=1, max_length=64)
    timestamp: datetime

    @field_validator("timestamp")
    @classmethod
    def require_aware_timestamp(cls, value: datetime) -> datetime:
        """Require an explicit timezone in protocol timestamps."""

        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must include a timezone")

        return value


class EnvironmentTelemetry(DeviceMessage):
    """Atmospheric and light telemetry."""

    temperature_c: Optional[float] = Field(default=None, ge=-20, le=60)
    humidity_pct: Optional[float] = Field(default=None, ge=0, le=100)
    light_raw: Optional[int] = Field(default=None, ge=0, le=4095)
    quality: Literal["ok", "degraded", "invalid"]


class SubstrateTelemetry(DeviceMessage):
    """Substrate moisture and reservoir telemetry."""

    substrate_moisture_raw: Optional[int] = Field(default=None, ge=0, le=4095)
    reservoir_level_raw: Optional[int] = Field(default=None, ge=0, le=4095)
    quality: Literal["ok", "degraded", "invalid"]


class DeviceStatus(DeviceMessage):
    """Operational status published by the ESP32."""

    uptime_s: int = Field(ge=0)
    wifi_rssi_dbm: Optional[int] = Field(default=None, ge=-127, le=0)
    mqtt_connected: bool
    camera_ready: bool
    sensors_ready: bool
    watchdog_enabled: bool
    reset_reason_code: int = Field(ge=0)
    pump_enabled: bool
    light_intensity_pct: int = Field(ge=0, le=100)


class CommandMessage(DeviceMessage):
    """Common envelope for expiring actuator commands."""

    action_id: str = Field(min_length=1, max_length=64)
    expires_at: datetime

    @field_validator("expires_at")
    @classmethod
    def require_aware_expiry(cls, value: datetime) -> datetime:
        """Require an explicit timezone in command timestamps."""

        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must include a timezone")

        return value

    @model_validator(mode="after")
    def require_future_expiry(self) -> "CommandMessage":
        """Reject a command whose expiry precedes its issue time."""

        timestamp_is_naive = self.timestamp.tzinfo is None
        expiry_is_naive = self.expires_at.tzinfo is None
        if timestamp_is_naive or expiry_is_naive:
            return self
        if self.expires_at <= self.timestamp:
            raise ValueError("expires_at must be after timestamp")

        return self


class IrrigationCommand(CommandMessage):
    """Request one bounded pump pulse."""

    duration_ms: int = Field(ge=100, le=3000)


class LightingCommand(CommandMessage):
    """Set the future grow-light output."""

    enabled: bool
    intensity_pct: int = Field(ge=0, le=100)

    @model_validator(mode="after")
    def require_consistent_intensity(self) -> "LightingCommand":
        """Require a disabled light to have zero intensity."""

        if not self.enabled and self.intensity_pct != 0:
            raise ValueError("disabled light must have zero intensity")

        return self


class ActionResult(DeviceMessage):
    """Execution acknowledgement produced by the ESP32."""

    action_id: str = Field(min_length=1, max_length=64)
    action_type: Literal["irrigation", "lighting"]
    status: Literal["executed", "rejected"]
    actual_duration_ms: Optional[int] = Field(default=None, ge=0)
    requested: Dict[str, Any]
    message: str = Field(max_length=256)


class ImageMetadata(StrictMessage):
    """Metadata returned after a JPEG upload."""

    image_id: str
    device_id: str
    captured_at: datetime
    received_at: datetime
    content_type: Literal["image/jpeg"] = "image/jpeg"
    size_bytes: int = Field(gt=0)
    path: str


class SensorReading(StrictMessage):
    """One normalized sensor reading returned by the API."""

    device_id: str
    sensor: str
    raw_value: Optional[float]
    calibrated_value: Optional[float]
    unit: Optional[str]
    quality: str
    recorded_at: datetime
    received_at: datetime

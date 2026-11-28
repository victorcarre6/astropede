#!/usr/bin/env python3
"""Run a protocol-compatible ESP32 simulator for M0 integration tests."""

import argparse
import base64
from datetime import datetime, timedelta, timezone
import json
import logging
import random
import signal
from threading import Event
import time
from typing import Optional

import httpx
import paho.mqtt.client as mqtt
from pydantic import ValidationError

from backend.esp.mqtt.client import (
    ACTION_RESULT_TOPIC,
    ENVIRONMENT_TOPIC,
    IRRIGATION_COMMAND_TOPIC,
    LIGHT_COMMAND_TOPIC,
    STATUS_TOPIC,
    SUBSTRATE_TOPIC,
)
from backend.models.messages import IrrigationCommand, LightingCommand


LOGGER = logging.getLogger("plantai.simulator")

SIMULATED_JPEG = base64.b64decode(
    "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAMCAgICAgMCAgIDAwMDBAYEBAQEBAgG"
    "BgUGCQgKCgkICQkKDA8MCgsOCwkJDRENDg8QEBEQCgwSExIQEw8QEBD/wAALCAAB"
    "AAEBAREA/8QAFAABAAAAAAAAAAAAAAAAAAAACf/EABQQAQAAAAAAAAAAAAAAAAAA"
    "AAD/2gAIAQEAAD8AVN//2Q=="
)


def timestamp_now() -> datetime:
    """Return a UTC timestamp rounded to milliseconds."""

    now = datetime.now(timezone.utc)

    return now.replace(microsecond=(now.microsecond // 1000) * 1000)


class Esp32Simulator:
    """Publish M0 telemetry and execute bounded simulated commands."""

    def __init__(
        self,
        device_id: str,
        mqtt_host: str,
        mqtt_port: int,
        api_url: str,
        interval_s: float,
    ):
        self.device_id = device_id
        self.mqtt_host = mqtt_host
        self.mqtt_port = mqtt_port
        self.api_url = api_url.rstrip("/")
        self.interval_s = interval_s
        self.started_at = time.monotonic()
        self.stop_requested = Event()
        self.connected = Event()
        self.light_intensity_pct = 0
        self.pump_enabled = False
        self.image_uploaded = False
        self.client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"{device_id}-simulator",
        )
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message

    def run(self) -> None:
        """Connect and publish until interrupted."""

        self.client.connect(self.mqtt_host, self.mqtt_port, keepalive=30)
        self.client.loop_start()
        if not self.connected.wait(timeout=10):
            raise RuntimeError("MQTT connection timed out")

        try:
            while not self.stop_requested.is_set():
                self.publish_telemetry()
                self.publish_status()
                if not self.image_uploaded:
                    self.upload_image()
                self.stop_requested.wait(self.interval_s)
        finally:
            self.pump_enabled = False
            self.light_intensity_pct = 0
            self.publish_status()
            self.client.disconnect()
            self.client.loop_stop()

    def stop(self, signum=None, frame=None) -> None:
        """Request a clean safe-state shutdown."""

        self.stop_requested.set()

    def publish_telemetry(self) -> None:
        """Publish plausible but explicitly simulated raw values."""

        timestamp = timestamp_now().isoformat().replace("+00:00", "Z")
        environment = {
            "schema_version": "1.0",
            "device_id": self.device_id,
            "timestamp": timestamp,
            "temperature_c": round(22.0 + random.uniform(-0.2, 0.2), 2),
            "humidity_pct": round(62.0 + random.uniform(-0.5, 0.5), 2),
            "light_raw": random.randint(1500, 1560),
            "quality": "ok",
        }
        substrate = {
            "schema_version": "1.0",
            "device_id": self.device_id,
            "timestamp": timestamp,
            "substrate_moisture_raw": random.randint(2120, 2190),
            "reservoir_level_raw": random.randint(2620, 2690),
            "quality": "ok",
        }

        self._publish(ENVIRONMENT_TOPIC, environment)
        self._publish(SUBSTRATE_TOPIC, substrate)

    def publish_status(self) -> None:
        """Publish simulator health and current actuator states."""

        status = {
            "schema_version": "1.0",
            "device_id": self.device_id,
            "timestamp": timestamp_now().isoformat().replace("+00:00", "Z"),
            "uptime_s": int(time.monotonic() - self.started_at),
            "wifi_rssi_dbm": -45,
            "mqtt_connected": self.connected.is_set(),
            "camera_ready": True,
            "sensors_ready": True,
            "watchdog_enabled": True,
            "reset_reason_code": 1,
            "pump_enabled": self.pump_enabled,
            "light_intensity_pct": self.light_intensity_pct,
        }
        self._publish(STATUS_TOPIC, status)

    def upload_image(self) -> None:
        """Upload one tiny JPEG through the production HTTP endpoint."""

        timestamp = timestamp_now().isoformat().replace("+00:00", "Z")
        headers = {
            "Content-Type": "image/jpeg",
            "X-Device-ID": self.device_id,
            "X-Timestamp": timestamp,
            "X-Schema-Version": "1.0",
        }

        try:
            response = httpx.post(
                f"{self.api_url}/api/v1/images",
                headers=headers,
                content=SIMULATED_JPEG,
                timeout=10,
            )
            response.raise_for_status()
        except httpx.HTTPError as error:
            log_content = f"JPEG upload failed: {error}"
            LOGGER.warning(log_content)

            return

        self.image_uploaded = True
        LOGGER.info("Simulated JPEG uploaded")

    def _publish(self, topic: str, payload: dict) -> None:
        """Publish one compact JSON payload with delivery acknowledgement."""

        content = json.dumps(payload, separators=(",", ":"))
        result = self.client.publish(topic, content, qos=1, retain=False)
        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError(f"MQTT publish failed on {topic}: {result.rc}")

    def _on_connect(self, client, userdata, flags, reason_code, properties) -> None:
        """Subscribe to both M0 actuator topics."""

        if reason_code != 0:
            raise RuntimeError(f"MQTT connection rejected: {reason_code}")

        subscriptions = [
            (IRRIGATION_COMMAND_TOPIC, 1),
            (LIGHT_COMMAND_TOPIC, 1),
        ]
        client.subscribe(subscriptions)
        self.connected.set()
        LOGGER.info("ESP32 simulator connected")

    def _on_disconnect(
        self,
        client,
        userdata,
        disconnect_flags,
        reason_code,
        properties,
    ) -> None:
        """Return simulated actuators to their safe state."""

        self.connected.clear()
        self.pump_enabled = False
        self.light_intensity_pct = 0

    def _on_message(self, client, userdata, message) -> None:
        """Validate and execute one targeted command."""

        if message.topic == IRRIGATION_COMMAND_TOPIC:
            self._execute_irrigation(message.payload)
        elif message.topic == LIGHT_COMMAND_TOPIC:
            self._execute_lighting(message.payload)

    def _execute_irrigation(self, payload: bytes) -> None:
        """Execute one bounded pump pulse."""

        try:
            command = IrrigationCommand.model_validate_json(payload)
        except ValidationError as error:
            self.pump_enabled = False
            self.light_intensity_pct = 0
            self._publish_rejection("irrigation", payload, error)

            return

        if not self._is_current_target(command.device_id, command.expires_at):
            self._publish_result(
                action_id=command.action_id,
                action_type="irrigation",
                status="rejected",
                requested={"duration_ms": command.duration_ms},
                message="wrong device or expired command",
            )

            return

        self.pump_enabled = True
        self.publish_status()
        time.sleep(command.duration_ms / 1000)
        self.pump_enabled = False
        self.publish_status()
        self._publish_result(
            action_id=command.action_id,
            action_type="irrigation",
            status="executed",
            requested={"duration_ms": command.duration_ms},
            message="simulated pump pulse completed",
            actual_duration_ms=command.duration_ms,
        )

    def _execute_lighting(self, payload: bytes) -> None:
        """Set the simulated light output."""

        try:
            command = LightingCommand.model_validate_json(payload)
        except ValidationError as error:
            self.pump_enabled = False
            self.light_intensity_pct = 0
            self._publish_rejection("lighting", payload, error)

            return

        if not self._is_current_target(command.device_id, command.expires_at):
            self._publish_result(
                action_id=command.action_id,
                action_type="lighting",
                status="rejected",
                requested={
                    "enabled": command.enabled,
                    "intensity_pct": command.intensity_pct,
                },
                message="wrong device or expired command",
            )

            return

        self.light_intensity_pct = command.intensity_pct
        self.publish_status()
        self._publish_result(
            action_id=command.action_id,
            action_type="lighting",
            status="executed",
            requested={
                "enabled": command.enabled,
                "intensity_pct": command.intensity_pct,
            },
            message="simulated light output updated",
        )

    def _is_current_target(self, device_id: str, expires_at: datetime) -> bool:
        """Accept only fresh commands addressed to this simulator."""

        return device_id == self.device_id and expires_at > timestamp_now()

    def _publish_rejection(
        self,
        action_type: str,
        payload: bytes,
        error: ValidationError,
    ) -> None:
        """Publish a rejection when an action id can be recovered."""

        try:
            raw = json.loads(payload)
        except (json.JSONDecodeError, UnicodeDecodeError):
            raw = {}
        action_id = raw.get("action_id")
        if not isinstance(action_id, str) or not action_id:
            return

        error_message = str(error).splitlines()[0]
        self._publish_result(
            action_id=action_id,
            action_type=action_type,
            status="rejected",
            requested={},
            message=error_message,
        )

    def _publish_result(
        self,
        action_id: str,
        action_type: str,
        status: str,
        requested: dict,
        message: str,
        actual_duration_ms: Optional[int] = None,
    ) -> None:
        """Publish one versioned actuator acknowledgement."""

        result = {
            "schema_version": "1.0",
            "device_id": self.device_id,
            "timestamp": timestamp_now().isoformat().replace("+00:00", "Z"),
            "action_id": action_id,
            "action_type": action_type,
            "status": status,
            "actual_duration_ms": actual_duration_ms,
            "requested": requested,
            "message": message,
        }
        self._publish(ACTION_RESULT_TOPIC, result)


def parse_args() -> argparse.Namespace:
    """Parse simulator options."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device-id", default="plantai-esp32-01")
    parser.add_argument("--mqtt-host", default="127.0.0.1")
    parser.add_argument("--mqtt-port", type=int, default=1883)
    parser.add_argument("--api-url", default="http://127.0.0.1:8000")
    parser.add_argument("--interval", type=float, default=5)

    return parser.parse_args()


def main() -> None:
    """Run the simulator CLI."""

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    args = parse_args()
    simulator = Esp32Simulator(
        device_id=args.device_id,
        mqtt_host=args.mqtt_host,
        mqtt_port=args.mqtt_port,
        api_url=args.api_url,
        interval_s=args.interval,
    )
    signal.signal(signal.SIGINT, simulator.stop)
    signal.signal(signal.SIGTERM, simulator.stop)
    simulator.run()


if __name__ == "__main__":
    main()

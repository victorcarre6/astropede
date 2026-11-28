#!/usr/bin/env python3
"""Verify the M0 protocol against a simulator or a wired ESP32."""

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from threading import Event, Lock
import time
from typing import Dict, Optional
from uuid import uuid4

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
from backend.models.messages import (
    ActionResult,
    DeviceStatus,
    EnvironmentTelemetry,
    IrrigationCommand,
    LightingCommand,
    SubstrateTelemetry,
)


def timestamp_now() -> datetime:
    """Return an aware UTC timestamp."""

    return datetime.now(timezone.utc)


class M0Verifier:
    """Collect protocol evidence and exercise both actuator contracts."""

    def __init__(
        self,
        device_id: str,
        mqtt_host: str,
        mqtt_port: int,
        api_url: str,
        timeout_s: float,
        pump_duration_ms: int,
    ):
        self.device_id = device_id
        self.mqtt_host = mqtt_host
        self.mqtt_port = mqtt_port
        self.api_url = api_url.rstrip("/")
        self.timeout_s = timeout_s
        self.pump_duration_ms = pump_duration_ms
        self.connected = Event()
        self.lock = Lock()
        self.messages: Dict[str, dict] = {}
        self.status_uptimes = []
        self.image_ids = set()
        self.started_at = timestamp_now()
        self.client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"m0-verifier-{uuid4().hex[:8]}",
        )
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message

    def verify(
        self,
        allow_actuation: bool,
        validation_level: str,
        pump_cycles: int,
        cycle_interval_s: float,
        light_hold_s: float,
        monitor_seconds: float,
        physical_confirmations: dict,
    ) -> dict:
        """Run protocol checks and return a durable report payload."""

        started_at = timestamp_now()
        self.started_at = started_at
        checks = {}
        evidence = {}

        try:
            health = httpx.get(f"{self.api_url}/api/v1/health", timeout=5)
            checks["backend_healthy"] = health.status_code == 200
            evidence["backend_health"] = health.json()
        except httpx.HTTPError as error:
            checks["backend_healthy"] = False
            evidence["backend_error"] = str(error)

            return self._build_report(started_at, validation_level, checks, evidence)

        self.client.connect(self.mqtt_host, self.mqtt_port, keepalive=30)
        self.client.loop_start()
        if not self.connected.wait(timeout=self.timeout_s):
            checks["mqtt_connected"] = False
            self.client.loop_stop()

            return self._build_report(started_at, validation_level, checks, evidence)

        checks["mqtt_connected"] = True

        try:
            telemetry_ready = self._wait_for_core_messages()
            checks.update(telemetry_ready)
            evidence["messages"] = self._snapshot_messages()

            image = self._wait_for_image()
            checks["jpeg_uploaded"] = image is not None
            evidence["latest_image"] = image

            safe_status = self._latest_status()
            safe_outputs = safe_status is not None
            if safe_status is not None:
                safe_outputs = not safe_status.pump_enabled
                safe_outputs = safe_outputs and safe_status.light_intensity_pct == 0
            checks["safe_outputs_observed"] = safe_outputs

            action_evidence = {}
            if allow_actuation:
                action_checks, action_evidence = self._verify_actions(
                    pump_cycles,
                    cycle_interval_s,
                    light_hold_s,
                )
                checks.update(action_checks)
                evidence["actions"] = action_evidence
            else:
                checks["pump_command_acknowledged"] = False
                checks["light_command_acknowledged"] = False
                evidence["actuation_skipped"] = (
                    "rerun with --allow-actuation after checking the physical setup"
                )

            if monitor_seconds > 0:
                self._monitor(monitor_seconds)

            reset_count = self._count_resets()
            checks["no_reset_observed"] = reset_count == 0
            evidence["monitor"] = {
                "requested_seconds": monitor_seconds,
                "status_samples": len(self.status_uptimes),
                "reset_count": reset_count,
                "image_ids_observed": sorted(self.image_ids),
            }

            if validation_level == "hardware_protocol":
                pump_completed = action_evidence.get("pump_cycles_completed", 0)
                checks["twenty_pump_cycles_without_reset"] = pump_completed >= 20
                checks["twenty_pump_cycles_without_reset"] &= reset_count == 0
                checks["twenty_jpegs_observed"] = len(self.image_ids) >= 20
                minimum_status_samples = int(monitor_seconds / 10 * 0.8)
                checks["one_hour_without_reset"] = monitor_seconds >= 3600
                checks["one_hour_without_reset"] &= reset_count == 0
                checks["one_hour_without_reset"] &= (
                    len(self.status_uptimes) >= minimum_status_samples
                )
                checks.update(physical_confirmations)
        finally:
            self.client.disconnect()
            self.client.loop_stop()

        return self._build_report(started_at, validation_level, checks, evidence)

    def _wait_for_core_messages(self) -> Dict[str, bool]:
        """Wait for environment, substrate, and status messages."""

        deadline = time.monotonic() + self.timeout_s
        while time.monotonic() < deadline:
            snapshot = self._snapshot_messages()
            checks = self._core_checks(snapshot)
            if all(checks.values()):
                break
            time.sleep(0.1)

        snapshot = self._snapshot_messages()

        return self._core_checks(snapshot)

    def _core_checks(self, snapshot: Dict[str, dict]) -> Dict[str, bool]:
        """Check that current telemetry is complete, plausible, and healthy."""

        environment_ok = ENVIRONMENT_TOPIC in snapshot
        if environment_ok:
            environment = EnvironmentTelemetry.model_validate(snapshot[ENVIRONMENT_TOPIC])
            environment_ok = environment.quality == "ok"
            environment_ok &= environment.temperature_c is not None
            environment_ok &= environment.humidity_pct is not None
            environment_ok &= environment.light_raw is not None

        substrate_ok = SUBSTRATE_TOPIC in snapshot
        if substrate_ok:
            substrate = SubstrateTelemetry.model_validate(snapshot[SUBSTRATE_TOPIC])
            substrate_ok = substrate.quality == "ok"
            substrate_ok &= substrate.substrate_moisture_raw is not None
            substrate_ok &= substrate.reservoir_level_raw is not None

        status_ok = STATUS_TOPIC in snapshot
        if status_ok:
            device_status = DeviceStatus.model_validate(snapshot[STATUS_TOPIC])
            status_ok = device_status.mqtt_connected
            status_ok &= device_status.camera_ready
            status_ok &= device_status.sensors_ready
            status_ok &= device_status.watchdog_enabled

        return {
            "environment_telemetry_received": environment_ok,
            "substrate_telemetry_received": substrate_ok,
            "device_status_received": status_ok,
        }

    def _wait_for_image(self) -> Optional[dict]:
        """Poll until the backend exposes a JPEG for the target device."""

        deadline = time.monotonic() + self.timeout_s
        url = f"{self.api_url}/api/v1/images/latest"
        while time.monotonic() < deadline:
            try:
                response = httpx.get(
                    url,
                    params={"device_id": self.device_id},
                    timeout=5,
                )
            except httpx.HTTPError:
                time.sleep(0.25)
                continue
            if response.status_code == 200:
                image = response.json()
                captured_at = datetime.fromisoformat(
                    image["captured_at"].replace("Z", "+00:00")
                )
                oldest_accepted = self.started_at - timedelta(minutes=5)
                if captured_at < oldest_accepted:
                    time.sleep(0.25)
                    continue
                self.image_ids.add(image["image_id"])

                return image
            time.sleep(0.25)

        return None

    def _verify_actions(
        self,
        pump_cycles: int,
        cycle_interval_s: float,
        light_hold_s: float,
    ):
        """Send bounded pump and light commands and await persisted results."""

        pump_results = []
        for cycle_index in range(pump_cycles):
            command_time = timestamp_now()
            pump_action_id = f"m0-pump-{uuid4().hex[:12]}"
            pump = IrrigationCommand(
                device_id=self.device_id,
                timestamp=command_time,
                action_id=pump_action_id,
                expires_at=command_time + timedelta(seconds=20),
                duration_ms=self.pump_duration_ms,
            )
            self._publish_command(IRRIGATION_COMMAND_TOPIC, pump)
            pump_result = self._wait_for_action(pump_action_id)
            pump_results.append(pump_result)

            last_cycle = cycle_index == pump_cycles - 1
            if not last_cycle and cycle_interval_s > 0:
                time.sleep(cycle_interval_s)

        light_on_time = timestamp_now()
        light_on_action_id = f"m0-light-on-{uuid4().hex[:12]}"
        light_on = LightingCommand(
            device_id=self.device_id,
            timestamp=light_on_time,
            action_id=light_on_action_id,
            expires_at=light_on_time + timedelta(seconds=20),
            enabled=True,
            intensity_pct=20,
        )
        self._publish_command(LIGHT_COMMAND_TOPIC, light_on)
        light_on_result = self._wait_for_action(light_on_action_id)
        if light_on_result is not None and light_hold_s > 0:
            time.sleep(light_hold_s)

        light_off_time = timestamp_now()
        light_off_action_id = f"m0-light-off-{uuid4().hex[:12]}"
        light_off = LightingCommand(
            device_id=self.device_id,
            timestamp=light_off_time,
            action_id=light_off_action_id,
            expires_at=light_off_time + timedelta(seconds=20),
            enabled=False,
            intensity_pct=0,
        )
        self._publish_command(LIGHT_COMMAND_TOPIC, light_off)
        light_off_result = self._wait_for_action(light_off_action_id)

        completed_pump_cycles = sum(
            result is not None and result.get("status") == "executed"
            for result in pump_results
        )
        pump_ok = completed_pump_cycles == pump_cycles
        light_ok = light_on_result is not None
        light_ok = light_ok and light_on_result.get("status") == "executed"
        light_ok = light_ok and light_off_result is not None
        light_ok = light_ok and light_off_result.get("status") == "executed"
        checks = {
            "pump_command_acknowledged": pump_ok,
            "light_command_acknowledged": light_ok,
        }
        evidence = {
            "pump_cycles_requested": pump_cycles,
            "pump_cycles_completed": completed_pump_cycles,
            "pump": pump_results,
            "light_on": light_on_result,
            "light_off": light_off_result,
        }

        return checks, evidence

    def _monitor(self, duration_s: float) -> None:
        """Observe image progress and device uptime for a fixed duration."""

        deadline = time.monotonic() + duration_s
        url = f"{self.api_url}/api/v1/images/latest"
        while time.monotonic() < deadline:
            try:
                response = httpx.get(
                    url,
                    params={"device_id": self.device_id},
                    timeout=5,
                )
            except httpx.HTTPError:
                time.sleep(2)
                continue
            if response.status_code == 200:
                image = response.json()
                self.image_ids.add(image["image_id"])
            time.sleep(2)

    def _count_resets(self) -> int:
        """Count uptime regressions observed in status messages."""

        reset_count = 0
        for previous, current in zip(self.status_uptimes, self.status_uptimes[1:]):
            if current < previous:
                reset_count += 1

        return reset_count

    def _publish_command(self, topic: str, command) -> None:
        """Publish one validated command."""

        payload = command.model_dump_json()
        result = self.client.publish(topic, payload, qos=1, retain=False)
        result.wait_for_publish(timeout=5)
        if not result.is_published():
            raise RuntimeError(f"command was not published on {topic}")

    def _wait_for_action(self, action_id: str) -> Optional[dict]:
        """Poll the API for one persisted hardware acknowledgement."""

        deadline = time.monotonic() + self.timeout_s
        url = f"{self.api_url}/api/v1/actions/{action_id}"
        while time.monotonic() < deadline:
            try:
                response = httpx.get(url, timeout=5)
            except httpx.HTTPError:
                time.sleep(0.1)
                continue
            if response.status_code == 200:
                return response.json()
            time.sleep(0.1)

        return None

    def _latest_status(self) -> Optional[DeviceStatus]:
        """Return the latest validated status captured by the verifier."""

        with self.lock:
            payload = self.messages.get(STATUS_TOPIC)
        if payload is None:
            return None

        return DeviceStatus.model_validate(payload)

    def _snapshot_messages(self) -> Dict[str, dict]:
        """Copy captured messages under the callback lock."""

        with self.lock:
            snapshot = dict(self.messages)

        return snapshot

    def _build_report(
        self,
        started_at: datetime,
        validation_level: str,
        checks: dict,
        evidence: dict,
    ) -> dict:
        """Build the final machine-readable verification report."""

        required_checks = [
            "backend_healthy",
            "mqtt_connected",
            "environment_telemetry_received",
            "substrate_telemetry_received",
            "device_status_received",
            "jpeg_uploaded",
            "safe_outputs_observed",
        ]
        if validation_level != "hardware_read_only":
            action_checks = [
                "pump_command_acknowledged",
                "light_command_acknowledged",
            ]
            required_checks.extend(action_checks)
        if validation_level == "hardware_protocol":
            hardware_checks = [
                "twenty_pump_cycles_without_reset",
                "twenty_jpegs_observed",
                "one_hour_without_reset",
                "physical_safe_boot_confirmed",
                "physical_pump_flow_confirmed",
                "physical_light_output_confirmed",
            ]
            required_checks.extend(hardware_checks)
        passed = all(checks.get(name) is True for name in required_checks)

        return {
            "schema_version": "1.0",
            "milestone": "M0",
            "validation_level": validation_level,
            "device_id": self.device_id,
            "started_at": started_at.isoformat(),
            "completed_at": timestamp_now().isoformat(),
            "passed": passed,
            "checks": checks,
            "evidence": evidence,
            "physical_checks_required": [
                "pump and light are OFF at boot and reset",
                "physical pump flow matches the command",
                "physical light output matches ON, intensity, and OFF",
                "20 pump plus capture cycles complete without brownout",
                "one-hour camera run completes without reset",
            ],
        }

    def _on_connect(self, client, userdata, flags, reason_code, properties) -> None:
        """Subscribe to all ESP32 evidence topics."""

        if reason_code != 0:
            return

        subscriptions = [
            (ENVIRONMENT_TOPIC, 1),
            (SUBSTRATE_TOPIC, 1),
            (STATUS_TOPIC, 1),
            (ACTION_RESULT_TOPIC, 1),
        ]
        client.subscribe(subscriptions)
        self.connected.set()

    def _on_message(self, client, userdata, message) -> None:
        """Retain the latest valid message for the target device."""

        models = {
            ENVIRONMENT_TOPIC: EnvironmentTelemetry,
            SUBSTRATE_TOPIC: SubstrateTelemetry,
            STATUS_TOPIC: DeviceStatus,
            ACTION_RESULT_TOPIC: ActionResult,
        }
        model = models.get(message.topic)
        if model is None:
            return

        try:
            parsed = model.model_validate_json(message.payload)
        except ValidationError:
            return
        if parsed.device_id != self.device_id:
            return

        with self.lock:
            self.messages[message.topic] = parsed.model_dump(mode="json")
            if message.topic == STATUS_TOPIC:
                self.status_uptimes.append(parsed.uptime_s)


def parse_args() -> argparse.Namespace:
    """Parse verifier options."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device-id", default="plantai-esp32-01")
    parser.add_argument("--mqtt-host", default="127.0.0.1")
    parser.add_argument("--mqtt-port", type=int, default=1883)
    parser.add_argument("--api-url", default="http://127.0.0.1:8000")
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--pump-duration-ms", type=int, default=500)
    parser.add_argument("--pump-cycles", type=int, default=1)
    parser.add_argument("--cycle-interval", type=float, default=2)
    parser.add_argument("--light-hold-seconds", type=float, default=2)
    parser.add_argument("--monitor-seconds", type=float, default=0)
    parser.add_argument(
        "--validation-level",
        choices=[
            "simulated_protocol",
            "hardware_read_only",
            "hardware_smoke",
            "hardware_protocol",
        ],
        default="simulated_protocol",
    )
    parser.add_argument(
        "--allow-actuation",
        action="store_true",
        help="Send a pump pulse and light ON/OFF commands.",
    )
    parser.add_argument("--confirm-safe-boot", action="store_true")
    parser.add_argument("--confirm-pump-flow", action="store_true")
    parser.add_argument("--confirm-light-output", action="store_true")
    parser.add_argument("--report-dir", type=Path, default=Path("data/reports"))

    args = parser.parse_args()
    if args.pump_cycles < 1:
        parser.error("--pump-cycles must be at least 1")
    if args.cycle_interval < 0:
        parser.error("--cycle-interval cannot be negative")
    if args.light_hold_seconds < 0 or args.light_hold_seconds > 30:
        parser.error("--light-hold-seconds must be between 0 and 30")
    if args.monitor_seconds < 0:
        parser.error("--monitor-seconds cannot be negative")
    if args.validation_level == "hardware_read_only" and args.allow_actuation:
        parser.error("hardware_read_only cannot be used with --allow-actuation")

    return args


def main() -> None:
    """Run verification and write one timestamped JSON report."""

    args = parse_args()
    verifier = M0Verifier(
        device_id=args.device_id,
        mqtt_host=args.mqtt_host,
        mqtt_port=args.mqtt_port,
        api_url=args.api_url,
        timeout_s=args.timeout,
        pump_duration_ms=args.pump_duration_ms,
    )
    physical_confirmations = {
        "physical_safe_boot_confirmed": args.confirm_safe_boot,
        "physical_pump_flow_confirmed": args.confirm_pump_flow,
        "physical_light_output_confirmed": args.confirm_light_output,
    }
    report = verifier.verify(
        allow_actuation=args.allow_actuation,
        validation_level=args.validation_level,
        pump_cycles=args.pump_cycles,
        cycle_interval_s=args.cycle_interval,
        light_hold_s=args.light_hold_seconds,
        monitor_seconds=args.monitor_seconds,
        physical_confirmations=physical_confirmations,
    )

    args.report_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    report_path = args.report_dir / f"m0-{args.validation_level}-{timestamp}.json"
    report_content = json.dumps(report, indent=2, sort_keys=True)
    report_path.write_text(report_content + "\n")

    print(report_content)
    print(f"report: {report_path}")
    raise SystemExit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()

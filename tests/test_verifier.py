"""M0 report gating tests."""

from datetime import datetime, timezone

from scripts.verify_m0 import (
    IRRIGATION_COMMAND_TOPIC,
    LIGHT_COMMAND_TOPIC,
    M0Verifier,
)


BASE_CHECKS = {
    "backend_healthy": True,
    "mqtt_connected": True,
    "environment_telemetry_received": True,
    "substrate_telemetry_received": True,
    "device_status_received": True,
    "jpeg_uploaded": True,
    "safe_outputs_observed": True,
    "pump_command_acknowledged": True,
    "light_command_acknowledged": True,
}


def build_verifier() -> M0Verifier:
    """Create a verifier without opening network connections."""

    return M0Verifier(
        device_id="plantai-esp32-01",
        mqtt_host="127.0.0.1",
        mqtt_port=1883,
        api_url="http://127.0.0.1:8000",
        timeout_s=1,
        pump_duration_ms=500,
    )


def test_simulated_protocol_can_pass_without_physical_claims() -> None:
    verifier = build_verifier()

    report = verifier._build_report(
        started_at=datetime.now(timezone.utc),
        validation_level="simulated_protocol",
        checks=dict(BASE_CHECKS),
        evidence={},
    )

    assert report["passed"] is True


def test_hardware_read_only_does_not_require_action_acknowledgements() -> None:
    verifier = build_verifier()
    checks = dict(BASE_CHECKS)
    checks["pump_command_acknowledged"] = False
    checks["light_command_acknowledged"] = False

    report = verifier._build_report(
        started_at=datetime.now(timezone.utc),
        validation_level="hardware_read_only",
        checks=checks,
        evidence={},
    )

    assert report["passed"] is True


def test_hardware_smoke_requires_action_acknowledgements() -> None:
    verifier = build_verifier()
    checks = dict(BASE_CHECKS)
    checks["pump_command_acknowledged"] = False

    report = verifier._build_report(
        started_at=datetime.now(timezone.utc),
        validation_level="hardware_smoke",
        checks=checks,
        evidence={},
    )

    assert report["passed"] is False


def test_action_verification_runs_all_cycles_and_forces_light_off(monkeypatch) -> None:
    verifier = build_verifier()
    published = []

    def capture_command(topic, command) -> None:
        published.append((topic, command))

    def acknowledge(action_id) -> dict:
        return {"action_id": action_id, "status": "executed"}

    monkeypatch.setattr(verifier, "_publish_command", capture_command)
    monkeypatch.setattr(verifier, "_wait_for_action", acknowledge)
    monkeypatch.setattr("scripts.verify_m0.time.sleep", lambda _seconds: None)

    checks, evidence = verifier._verify_actions(
        pump_cycles=3,
        cycle_interval_s=1,
        light_hold_s=5,
    )

    topics = [topic for topic, _command in published]
    assert topics == [
        IRRIGATION_COMMAND_TOPIC,
        IRRIGATION_COMMAND_TOPIC,
        IRRIGATION_COMMAND_TOPIC,
        LIGHT_COMMAND_TOPIC,
        LIGHT_COMMAND_TOPIC,
    ]
    assert published[-2][1].intensity_pct == 20
    assert published[-1][1].intensity_pct == 0
    assert published[-1][1].timestamp >= published[-2][1].timestamp
    assert checks == {
        "pump_command_acknowledged": True,
        "light_command_acknowledged": True,
    }
    assert evidence["pump_cycles_completed"] == 3


def test_hardware_protocol_requires_endurance_and_manual_evidence() -> None:
    verifier = build_verifier()

    report = verifier._build_report(
        started_at=datetime.now(timezone.utc),
        validation_level="hardware_protocol",
        checks=dict(BASE_CHECKS),
        evidence={},
    )

    assert report["passed"] is False

"""Protocol contract tests."""

from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from backend.models.messages import IrrigationCommand, LightingCommand


def test_irrigation_command_accepts_bounded_pulse() -> None:
    now = datetime.now(timezone.utc)

    command = IrrigationCommand(
        device_id="plantai-esp32-01",
        timestamp=now,
        action_id="pump-test",
        expires_at=now + timedelta(seconds=10),
        duration_ms=500,
    )

    assert command.duration_ms == 500


@pytest.mark.parametrize("duration_ms", [0, 99, 3001])
def test_irrigation_command_rejects_unsafe_duration(duration_ms: int) -> None:
    now = datetime.now(timezone.utc)

    with pytest.raises(ValidationError):
        IrrigationCommand(
            device_id="plantai-esp32-01",
            timestamp=now,
            action_id="pump-test",
            expires_at=now + timedelta(seconds=10),
            duration_ms=duration_ms,
        )


def test_command_rejects_naive_or_expired_timestamp() -> None:
    now = datetime.now(timezone.utc)

    with pytest.raises(ValidationError):
        LightingCommand(
            device_id="plantai-esp32-01",
            timestamp=now.replace(tzinfo=None),
            action_id="light-test",
            expires_at=now + timedelta(seconds=10),
            enabled=True,
            intensity_pct=25,
        )

    with pytest.raises(ValidationError):
        LightingCommand(
            device_id="plantai-esp32-01",
            timestamp=now,
            action_id="light-test",
            expires_at=now - timedelta(seconds=1),
            enabled=True,
            intensity_pct=25,
        )


def test_disabled_light_requires_zero_intensity() -> None:
    now = datetime.now(timezone.utc)

    with pytest.raises(ValidationError):
        LightingCommand(
            device_id="plantai-esp32-01",
            timestamp=now,
            action_id="light-test",
            expires_at=now + timedelta(seconds=10),
            enabled=False,
            intensity_pct=25,
        )


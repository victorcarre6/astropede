"""Runtime configuration loaded from environment variables."""

from dataclasses import dataclass
import os
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    """PlantAI runtime settings."""

    database_path: Path = Path("data/plantai.db")
    images_dir: Path = Path("data/images")
    mqtt_host: str = "127.0.0.1"
    mqtt_port: int = 1883
    mqtt_enabled: bool = True
    mqtt_client_id: str = "plantai-backend"
    max_image_bytes: int = 8 * 1024 * 1024


def load_settings() -> Settings:
    """Load runtime settings from the process environment."""

    mqtt_enabled = os.getenv("PLANTAI_MQTT_ENABLED", "true").lower() == "true"

    return Settings(
        database_path=Path(os.getenv("PLANTAI_DATABASE_PATH", "data/plantai.db")),
        images_dir=Path(os.getenv("PLANTAI_IMAGES_DIR", "data/images")),
        mqtt_host=os.getenv("PLANTAI_MQTT_HOST", "127.0.0.1"),
        mqtt_port=int(os.getenv("PLANTAI_MQTT_PORT", "1883")),
        mqtt_enabled=mqtt_enabled,
        mqtt_client_id=os.getenv("PLANTAI_MQTT_CLIENT_ID", "plantai-backend"),
        max_image_bytes=int(os.getenv("PLANTAI_MAX_IMAGE_BYTES", str(8 * 1024 * 1024))),
    )


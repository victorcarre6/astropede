"""HTTP ingestion and read API tests."""

from datetime import datetime, timezone

from fastapi.testclient import TestClient

from backend.api.app import create_app
from backend.core.config import Settings


def test_image_round_trip(tmp_path) -> None:
    settings = Settings(
        database_path=tmp_path / "plantai.db",
        images_dir=tmp_path / "images",
        mqtt_enabled=False,
    )
    app = create_app(settings)
    timestamp = datetime.now(timezone.utc).isoformat()
    headers = {
        "Content-Type": "image/jpeg",
        "X-Device-ID": "plantai-esp32-01",
        "X-Timestamp": timestamp,
        "X-Schema-Version": "1.0",
    }

    with TestClient(app) as client:
        response = client.post("/api/v1/images", headers=headers, content=b"\xff\xd8M0\xff\xd9")
        latest = client.get("/api/v1/images/latest")

    assert response.status_code == 201
    assert latest.status_code == 200
    assert latest.json()["image_id"] == response.json()["image_id"]
    assert latest.json()["size_bytes"] == 6


def test_image_rejects_non_jpeg_body(tmp_path) -> None:
    settings = Settings(
        database_path=tmp_path / "plantai.db",
        images_dir=tmp_path / "images",
        mqtt_enabled=False,
    )
    app = create_app(settings)
    headers = {
        "Content-Type": "image/jpeg",
        "X-Device-ID": "plantai-esp32-01",
        "X-Timestamp": datetime.now(timezone.utc).isoformat(),
        "X-Schema-Version": "1.0",
    }

    with TestClient(app) as client:
        response = client.post("/api/v1/images", headers=headers, content=b"not-a-jpeg")

    assert response.status_code == 422
    assert response.json()["detail"] == "invalid JPEG markers"


def test_health_without_mqtt(tmp_path) -> None:
    settings = Settings(
        database_path=tmp_path / "plantai.db",
        images_dir=tmp_path / "images",
        mqtt_enabled=False,
    )
    app = create_app(settings)

    with TestClient(app) as client:
        response = client.get("/api/v1/health")

    assert response.json() == {
        "status": "ok",
        "database": True,
        "mqtt_enabled": False,
        "mqtt_connected": None,
    }


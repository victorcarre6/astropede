"""FastAPI application for M0 ingestion and inspection."""

from contextlib import asynccontextmanager
from datetime import datetime
import logging
from typing import Optional

from fastapi import FastAPI, Header, HTTPException, Query, Request, status

from backend.core.config import Settings, load_settings
from backend.db.database import Database
from backend.esp.mqtt.client import MqttIngestor
from backend.models.messages import ImageMetadata
from backend.services.images import ImageService, InvalidImage
from backend.services.telemetry import TelemetryService


LOGGER = logging.getLogger(__name__)


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    """Create one configured PlantAI API instance."""

    runtime_settings = settings or load_settings()
    database = Database(runtime_settings.database_path)
    telemetry = TelemetryService(database)
    images = ImageService(
        database=database,
        images_dir=runtime_settings.images_dir,
        max_image_bytes=runtime_settings.max_image_bytes,
    )
    mqtt_ingestor = MqttIngestor(
        database=database,
        service=telemetry,
        host=runtime_settings.mqtt_host,
        port=runtime_settings.mqtt_port,
        client_id=runtime_settings.mqtt_client_id,
    )

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        """Initialize durable state and optional MQTT ingestion."""

        database.initialize()
        if runtime_settings.mqtt_enabled:
            mqtt_ingestor.start()

        yield

        if runtime_settings.mqtt_enabled:
            mqtt_ingestor.stop()

    app = FastAPI(title="PlantAI", version="0.1.0", lifespan=lifespan)
    app.state.settings = runtime_settings
    app.state.database = database
    app.state.mqtt_ingestor = mqtt_ingestor

    @app.get("/api/v1/health")
    def health():
        """Expose backend and broker health."""

        database_healthy = database.is_healthy()
        mqtt_connected = mqtt_ingestor.connected.is_set()
        if not runtime_settings.mqtt_enabled:
            mqtt_connected = None

        return {
            "status": "ok" if database_healthy else "degraded",
            "database": database_healthy,
            "mqtt_enabled": runtime_settings.mqtt_enabled,
            "mqtt_connected": mqtt_connected,
        }

    @app.post(
        "/api/v1/images",
        response_model=ImageMetadata,
        status_code=status.HTTP_201_CREATED,
    )
    async def upload_image(
        request: Request,
        device_id: str = Header(alias="X-Device-ID"),
        timestamp_header: str = Header(alias="X-Timestamp"),
        schema_version: str = Header(alias="X-Schema-Version"),
    ):
        """Accept one bounded raw JPEG body from the ESP32."""

        if schema_version != "1.0":
            raise HTTPException(status_code=422, detail="unsupported schema version")

        try:
            captured_at = datetime.fromisoformat(timestamp_header.replace("Z", "+00:00"))
        except ValueError as error:
            raise HTTPException(status_code=422, detail="invalid X-Timestamp") from error

        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                declared_size = int(content_length)
            except ValueError as error:
                raise HTTPException(status_code=400, detail="invalid Content-Length") from error
            if declared_size > runtime_settings.max_image_bytes:
                raise HTTPException(status_code=413, detail="image too large")

        content = await request.body()
        content_type = request.headers.get("content-type", "")

        try:
            return images.store(device_id, captured_at, content_type, content)
        except InvalidImage as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

    @app.get("/api/v1/images/latest")
    def latest_image(device_id: Optional[str] = Query(default=None)):
        """Return metadata for the newest stored image."""

        image = database.latest_image(device_id)
        if image is None:
            raise HTTPException(status_code=404, detail="no image found")

        return image

    @app.get("/api/v1/telemetry/latest")
    def latest_telemetry(device_id: Optional[str] = Query(default=None)):
        """Return the newest value for each known sensor."""

        return database.latest_sensor_readings(device_id)

    @app.get("/api/v1/actions/{action_id}")
    def action_result(action_id: str):
        """Return the newest result for one actuator action."""

        result = database.latest_action_result(action_id)
        if result is None:
            raise HTTPException(status_code=404, detail="action not found")

        return result

    return app


app = create_app()


def run() -> None:
    """Run the development API on every local interface."""

    import uvicorn

    uvicorn.run("backend.api.app:app", host="0.0.0.0", port=8000)

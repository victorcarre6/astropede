"""Validate and persist JPEG frames received from the ESP32."""

from datetime import datetime, timezone
from pathlib import Path
import re
from uuid import uuid4

from backend.db.database import Database
from backend.models.messages import ImageMetadata


DEVICE_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")


class InvalidImage(ValueError):
    """Raised when an uploaded image violates the M0 contract."""


class ImageService:
    """Persist bounded JPEG uploads and their metadata."""

    def __init__(self, database: Database, images_dir: Path, max_image_bytes: int):
        self.database = database
        self.images_dir = images_dir
        self.max_image_bytes = max_image_bytes

    def store(
        self,
        device_id: str,
        captured_at: datetime,
        content_type: str,
        content: bytes,
    ) -> ImageMetadata:
        """Validate and atomically store one raw JPEG body."""

        self._validate(device_id, captured_at, content_type, content)

        # destination stable et non contrôlée par l'appelant
        received_at = datetime.now(timezone.utc)
        image_id = str(uuid4())
        day = captured_at.astimezone(timezone.utc).strftime("%Y-%m-%d")
        destination_dir = self.images_dir / device_id / day
        destination_dir.mkdir(parents=True, exist_ok=True)
        destination = destination_dir / f"{image_id}.jpg"
        temporary = destination.with_suffix(".jpg.part")

        # écriture atomique avant indexation en base
        temporary.write_bytes(content)
        temporary.replace(destination)

        metadata = ImageMetadata(
            image_id=image_id,
            device_id=device_id,
            captured_at=captured_at,
            received_at=received_at,
            size_bytes=len(content),
            path=str(destination),
        )
        self.database.insert_image(metadata)

        return metadata

    def _validate(
        self,
        device_id: str,
        captured_at: datetime,
        content_type: str,
        content: bytes,
    ) -> None:
        """Reject unsafe metadata and malformed or oversized JPEG bodies."""

        if DEVICE_ID_PATTERN.fullmatch(device_id) is None:
            raise InvalidImage("invalid X-Device-ID header")
        if captured_at.tzinfo is None or captured_at.utcoffset() is None:
            raise InvalidImage("X-Timestamp must include a timezone")
        if content_type != "image/jpeg":
            raise InvalidImage("Content-Type must be image/jpeg")
        if not content:
            raise InvalidImage("empty image")
        if len(content) > self.max_image_bytes:
            raise InvalidImage("image exceeds configured size limit")
        if not content.startswith(b"\xff\xd8") or not content.endswith(b"\xff\xd9"):
            raise InvalidImage("invalid JPEG markers")


"""MQTT ingestion for messages produced by the PlantAI ESP32."""

import logging
from threading import Event
from typing import Callable, Dict, Type

import paho.mqtt.client as mqtt
from pydantic import ValidationError

from backend.db.database import Database
from backend.models.messages import (
    ActionResult,
    DeviceStatus,
    EnvironmentTelemetry,
    StrictMessage,
    SubstrateTelemetry,
)
from backend.services.telemetry import TelemetryService


LOGGER = logging.getLogger(__name__)

ENVIRONMENT_TOPIC = "plantai/telemetry/environment"
SUBSTRATE_TOPIC = "plantai/telemetry/substrate"
STATUS_TOPIC = "plantai/device/status"
IRRIGATION_COMMAND_TOPIC = "plantai/action/irrigation/set"
LIGHT_COMMAND_TOPIC = "plantai/action/light/set"
ACTION_RESULT_TOPIC = "plantai/action/result"


class MqttIngestor:
    """Subscribe to fixed M0 topics and persist valid payloads."""

    def __init__(
        self,
        database: Database,
        service: TelemetryService,
        host: str,
        port: int,
        client_id: str,
    ):
        self.database = database
        self.service = service
        self.host = host
        self.port = port
        self.connected = Event()
        self.client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=client_id,
        )
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message

        self._handlers: Dict[str, Callable[[StrictMessage], None]] = {
            ENVIRONMENT_TOPIC: self.service.ingest_environment,
            SUBSTRATE_TOPIC: self.service.ingest_substrate,
            STATUS_TOPIC: self.service.ingest_status,
            ACTION_RESULT_TOPIC: self.service.ingest_action_result,
        }
        self._models: Dict[str, Type[StrictMessage]] = {
            ENVIRONMENT_TOPIC: EnvironmentTelemetry,
            SUBSTRATE_TOPIC: SubstrateTelemetry,
            STATUS_TOPIC: DeviceStatus,
            ACTION_RESULT_TOPIC: ActionResult,
        }

    def start(self) -> None:
        """Connect asynchronously and start Paho's network thread."""

        self.client.connect_async(self.host, self.port, keepalive=30)
        self.client.loop_start()

    def stop(self) -> None:
        """Stop the network thread and close the broker connection."""

        self.client.disconnect()
        self.client.loop_stop()
        self.connected.clear()

    def handle_message(self, topic: str, payload: bytes) -> bool:
        """Validate and persist one inbound MQTT message."""

        model = self._models.get(topic)
        handler = self._handlers.get(topic)
        if model is None or handler is None:
            self.database.insert_event(
                level="warning",
                category="mqtt_unknown_topic",
                message=topic,
            )

            return False

        try:
            message = model.model_validate_json(payload)
        except (ValidationError, ValueError) as error:
            error_text = str(error)
            self.database.insert_event(
                level="warning",
                category="mqtt_invalid_payload",
                message=topic,
                payload=error_text,
            )

            return False

        handler(message)

        return True

    def _on_connect(self, client, userdata, flags, reason_code, properties) -> None:
        """Subscribe once the broker accepts the connection."""

        if reason_code != 0:
            log_content = f"MQTT connection rejected: {reason_code}"
            LOGGER.error(log_content)

            return

        subscriptions = [(topic, 1) for topic in self._models]
        client.subscribe(subscriptions)
        self.connected.set()

        # logging
        LOGGER.info("MQTT ingestion connected")

    def _on_disconnect(
        self,
        client,
        userdata,
        disconnect_flags,
        reason_code,
        properties,
    ) -> None:
        """Expose a disconnected health state."""

        self.connected.clear()

        # logging
        log_content = f"MQTT ingestion disconnected: {reason_code}"
        LOGGER.warning(log_content)

    def _on_message(self, client, userdata, message) -> None:
        """Route a Paho message through the testable ingestion method."""

        accepted = self.handle_message(message.topic, message.payload)
        if not accepted:
            log_content = f"Rejected MQTT message on {message.topic}"
            LOGGER.warning(log_content)


# =============================================================
# mqtt_client.py — MQTT Client Singleton
# =============================================================

import json
import logging
import uuid
from datetime import datetime
from typing import Optional

import paho.mqtt.client as mqtt

from config import (
    MQTT_BROKER, MQTT_PORT, MQTT_CLIENT_ID,
    MQTT_TOPIC_ALERTS, MQTT_TOPIC_SECURITY,
    MQTT_TOPIC_ROOM_STATUS, MQTT_TOPIC_ADMIN,
)

logger = logging.getLogger(__name__)

_client: Optional[mqtt.Client] = None


def get_client() -> Optional[mqtt.Client]:
    return _client


def _on_connect(client, userdata, flags, rc):
    if rc == 0:
        logger.info("MQTT connected → %s:%s", MQTT_BROKER, MQTT_PORT)
        # Subscribe to all Master Pi topics
        topics = [
            (MQTT_TOPIC_ALERTS,      1),
            (MQTT_TOPIC_SECURITY,    1),
            (MQTT_TOPIC_ROOM_STATUS, 1),
            (MQTT_TOPIC_ADMIN,       1),
        ]
        client.subscribe(topics)
        logger.info(
            "MQTT subscribed: alerts, security, room_status, admin"
        )
    else:
        logger.error("MQTT connect failed — rc=%s", rc)


def _on_disconnect(client, userdata, rc):
    if rc != 0:
        logger.warning(
            "MQTT unexpected disconnect (rc=%s), reconnecting...", rc
        )


def _on_message(client, userdata, msg):
    topic = msg.topic
    logger.debug("[MQTT ←] topic=%s", topic)
    handler = userdata.get("handlers", {}).get(topic)
    if handler:
        try:
            handler(msg)
        except Exception as exc:
            logger.error("MQTT handler error [%s]: %s", topic, exc)
    else:
        logger.debug("No handler for topic: %s", topic)


def register_handler(topic: str, handler_fn) -> None:
    global _client
    if _client is None:
        if not hasattr(register_handler, "_pending"):
            register_handler._pending = {}
        register_handler._pending[topic] = handler_fn
    else:
        _client._userdata.setdefault("handlers", {})[topic] = handler_fn


def start(blocking: bool = False) -> mqtt.Client:
    global _client
    pending = getattr(register_handler, "_pending", {})
    unique_client_id = f"{MQTT_CLIENT_ID}_{uuid.uuid4().hex[:8]}"
    _client = mqtt.Client(
        client_id=unique_client_id,
        clean_session=True,
        userdata={"handlers": pending},
    )

    logger.info("MQTT listener client id: %s", unique_client_id)
    _client.on_connect    = _on_connect
    _client.on_disconnect = _on_disconnect
    _client.on_message    = _on_message
    _client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
    if blocking:
        _client.loop_forever()
    else:
        _client.loop_start()
    return _client


def stop() -> None:
    if _client:
        _client.loop_stop()
        _client.disconnect()
        logger.info("MQTT disconnected.")


def publish(topic: str, payload: dict, qos: int = 1) -> None:
    if _client is None:
        raise RuntimeError("MQTT client not started.")
    message = json.dumps(payload)
    result  = _client.publish(topic, message, qos=qos)
    if result.rc != mqtt.MQTT_ERR_SUCCESS:
        logger.error("MQTT publish failed on %s", topic)
    else:
        logger.info("[MQTT →] topic=%s", topic)


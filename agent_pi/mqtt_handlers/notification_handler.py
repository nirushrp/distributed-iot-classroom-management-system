# =============================================================
# mqtt_handlers/notification_handler.py
#
# Handles messages on topic: system/notifications
# =============================================================

import json
import logging
from datetime import datetime
from typing import List

logger = logging.getLogger(__name__)

_store: List[dict] = []
MAX_STORED = 50


def handle_notification(msg) -> None:
    #Process an incoming MQTT notification message.Stores it in memory and logs it to terminal and file.
    raw = msg.payload.decode("utf-8", errors="replace")
    logger.info("[NOTIFICATION] topic=%s  payload=%s", msg.topic, raw)

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        payload = {"raw": raw}

    envelope = {
        "topic":       msg.topic,
        "payload":     payload,
        "received_at": datetime.utcnow().isoformat() + "Z",
    }

    _store.append(envelope)
    if len(_store) > MAX_STORED:
        _store.pop(0)

    logger.info("[NOTIFICATION] %s", payload.get("message", raw))


def get_notifications() -> List[dict]:
    #Return a copy of all stored notifications.
    return list(_store)

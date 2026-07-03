# =============================================================
# mqtt_handlers/alert_handler.py
#
# Handles messages on topic: system/alerts
# These are broadcast alerts published by Admin via Master Pi.
# =============================================================

import json
import logging
from datetime import datetime
from typing import List

logger = logging.getLogger(__name__)

_store: List[dict] = []
MAX_STORED = 50


def handle_alert(msg) -> None:
    # Process an incoming MQTT alert message.Stores it in memory and logs a WARNING to terminal and file.
   
    raw = msg.payload.decode("utf-8", errors="replace")
    logger.warning("[ALERT] topic=%s  payload=%s", msg.topic, raw)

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

    logger.warning("[ALERT] %s", payload.get("message", raw))


def get_alerts() -> List[dict]:
    # Return a copy of all stored alerts.
    return list(_store)

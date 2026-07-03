# =============================================================
# mqtt_handlers/__init__.py
# MQTT handler wiring for Agent Pi
# =============================================================

import json
import logging

import mqtt_client
from config import (
    MQTT_TOPIC_ALERTS,
    MQTT_TOPIC_SECURITY,
    MQTT_TOPIC_ROOM_STATUS,
    MQTT_TOPIC_ADMIN,
)
from mqtt_handlers.alert_handler import handle_alert
from mqtt_handlers.notification_handler import handle_notification
from mqtt_handlers.fault_handler import handle_fault

logger = logging.getLogger(__name__)


def _payload_from_msg(msg):
    """Safely decode MQTT payload into a dictionary."""
    try:
        return json.loads(msg.payload.decode("utf-8", errors="replace"))
    except Exception:
        return {}


def _is_fault_payload(payload: dict) -> bool:
    """Return True when any supported MQTT payload represents a room fault."""
    status = str(payload.get("new_status", payload.get("status", ""))).lower()
    event_type = str(payload.get("type", "")).lower()
    message = str(payload.get("message", "")).lower()

    return (
        status == "fault"
        or event_type == "fault"
        or "fault" in message
    )


def handle_alert_or_fault(msg) -> None:
    """
    Alerts may be normal announcements or fault alerts.
    Normal alert -> alert handler.
    Fault alert  -> alert handler + Sense HAT fault warning.
    """
    payload = _payload_from_msg(msg)

    handle_alert(msg)

    if _is_fault_payload(payload):
        handle_fault(msg)


def handle_status_or_fault(msg) -> None:
    """
    Room status updates should still be stored as notifications.
    If the status is Fault, Agent Pi must also trigger the red LED warning.
    """
    payload = _payload_from_msg(msg)

    handle_notification(msg)

    if _is_fault_payload(payload):
        handle_fault(msg)


def setup_handlers() -> None:
    """Wire handlers to Master/Room Pi MQTT topics."""

    # piot/classroom/alerts
    # Handles normal alerts and also triggers LED if alert is a fault.
    mqtt_client.register_handler(MQTT_TOPIC_ALERTS, handle_alert_or_fault)

    # piot/classroom/security
    # Direct security fault notification; always handled by fault handler.
    mqtt_client.register_handler(MQTT_TOPIC_SECURITY, handle_fault)

    # piot/classroom/room_status
    # Handles normal status changes and triggers LED if status becomes Fault.
    mqtt_client.register_handler(MQTT_TOPIC_ROOM_STATUS, handle_status_or_fault)

    # piot/classroom/admin
    mqtt_client.register_handler(MQTT_TOPIC_ADMIN, handle_notification)

    logger.info("MQTT handlers registered for alerts, security, room_status, and admin.")
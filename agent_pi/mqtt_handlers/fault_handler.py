import json
import logging
from datetime import datetime
from typing import List

logger = logging.getLogger(__name__)

# Sense HAT — real Pi first, emulator second
try:
    from sense_hat import SenseHat
    logger.info("Sense HAT: using real hardware")
except ImportError:
    try:
        from sense_emu import SenseHat
        logger.info("Sense HAT: using emulator (sense_emu)")
    except ImportError:
        SenseHat = None
        logger.warning("Sense HAT: neither sense_hat nor sense_emu installed")

_store: List[dict] = []
MAX_STORED = 50
_current_role: str = "user"


def set_role(role: str) -> None:
    global _current_role
    _current_role = role
    logger.info("Fault handler: role set to '%s'", role)


def handle_fault(msg) -> None:
    raw = msg.payload.decode("utf-8", errors="replace")
    logger.warning("[FAULT] topic=%s payload=%s", msg.topic, raw)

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

    room_name = payload.get("room_name",
                payload.get("room_id", "Unknown"))
    logger.warning("[FAULT] Room %s reported as faulty.", room_name)

    # Trigger Sense HAT for ALL roles — everyone must see fault
    _trigger_sense_hat(str(room_name))


def _trigger_sense_hat(room_name: str) -> None:
    if SenseHat is None:
        logger.warning(
            "[SENSE HAT] Skipped — not installed. Room: %s", room_name)
        return
    try:
        import time
        sense = SenseHat()
        RED   = (255, 0, 0)
        OFF   = (0,   0, 0)

        # Flash red 5 times
        for _ in range(5):
            sense.clear(RED)
            time.sleep(0.4)
            sense.clear(OFF)
            time.sleep(0.25)

        # Scroll fault message
        sense.show_message(
            f"FAULT: {room_name}",
            text_colour=RED,
            scroll_speed=0.07,
        )
        sense.clear()

    except Exception as exc:
        logger.error("[SENSE HAT] Error: %s", exc)


def get_faults() -> List[dict]:
    return list(_store)

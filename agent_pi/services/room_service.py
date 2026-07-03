# =============================================================
# services/room_service.py — Room Status & Fault Service
# =============================================================

import logging

import socket_client as sc
from socket_client import SocketError
from utils.validators import validate_room_id
from config import VALID_STATUSES, ROLE_SECURITY, ROLE_ADMIN

logger = logging.getLogger(__name__)


def report_fault(user_id: int, room_id: str) -> dict:
    if not user_id:
        return {"success": False, "message": "Please log in first."}

    error = validate_room_id(room_id)
    if error:
        return {"success": False, "message": error}

    try:
        rid = int(room_id)
    except (ValueError, TypeError):
        return {"success": False, "message": "Invalid room ID."}

    try:
        response = sc.report_fault(rid, int(user_id))
    except SocketError as exc:
        return {"success": False, "message": str(exc)}

    if response.get("status") == "success":
        logger.warning("Fault reported: room=%s by user=%s", room_id, user_id)
        return {
            "success": True,
            "message": f"Fault reported for room {room_id}. Security staff and Admin have been notified.",
        }

    return {"success": False, "message": response.get("message", "Fault report failed.")}


def update_room_status(user_id: int, role: str, room_id: str, new_status: str) -> dict:
    if not user_id:
        return {"success": False, "message": "Please log in first."}

    if role not in (ROLE_SECURITY, ROLE_ADMIN):
        return {"success": False, "message": "Only Security Staff and Admin can update room status."}

    error = validate_room_id(room_id)
    if error:
        return {"success": False, "message": error}

    if new_status not in VALID_STATUSES:
        return {"success": False, "message": f"Invalid status. Choose: {', '.join(VALID_STATUSES)}"}

    rid = room_id

    try:
        response = sc.update_room_status(rid, new_status, int(user_id))
    except SocketError as exc:
        return {"success": False, "message": str(exc)}

    if response.get("status") == "success":
        logger.info("Room %s → %s by user=%s", room_id, new_status, user_id)
        return {"success": True, "message": f"Room {room_id} status updated to '{new_status}'."}

    return {"success": False, "message": response.get("message", "Status update failed.")}

def get_room_info_for_security(room_id: str = "1") -> dict:
    """
    Fetch current room status for the Security Staff update page.
    Uses numeric room_id for compatibility with Master Pi get_room_info.
    """
    lookup_id = str(room_id or "1").strip()

    # Current integrated system uses A101 as room_id 1.
    # This keeps display lookup working even if staff type A101.
    if lookup_id.upper() == "A101":
        lookup_id = "1"

    try:
        response = sc.get_room_info(lookup_id)
    except SocketError as exc:
        return {
            "success": False,
            "message": str(exc),
            "room": None
        }

    if response.get("status") == "success":
        return {
            "success": True,
            "message": "Room information loaded.",
            "room": response.get("room")
        }

    return {
        "success": False,
        "message": response.get("message", "Could not load room information."),
        "room": None
    }

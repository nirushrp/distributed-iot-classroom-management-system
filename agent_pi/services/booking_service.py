# =============================================================
# services/booking_service.py — Booking Business Logic
# =============================================================
import os
import logging

import socket_client as sc
from socket_client import SocketError
from utils.validators import validate_booking_inputs, validate_room_id

logger = logging.getLogger(__name__)


def _combine_datetime(date_str, time_str):
    return f"{date_str} {time_str}:00"


def search_rooms(user_id, booking_date, start_time, end_time):
    if not user_id:
        return {
            "success": False,
            "rooms": [],
            "message": "Please log in."
        }

    error = validate_booking_inputs(booking_date, start_time, end_time)
    if error:
        return {
            "success": False,
            "rooms": [],
            "message": error
        }

    start_dt = _combine_datetime(booking_date, start_time)
    end_dt = _combine_datetime(booking_date, end_time)

    try:
        response = sc.search_rooms(start_dt, end_dt)
    except SocketError as exc:
        return {
            "success": False,
            "rooms": [],
            "message": str(exc)
        }

    if response.get("status") == "success":
        rooms = response.get("rooms", [])
        return {
            "success": True,
            "rooms": rooms,
            "message": f"{len(rooms)} room(s) available."
        }

    return {
        "success": False,
        "rooms": [],
        "message": response.get("message", "Search failed.")
    }


def book_room(user_id, room_id, booking_date, start_time, end_time):
    if not user_id:
        return {
            "success": False,
            "booking_token": None,
            "qr_code": None,
            "qr_url": None,
            "message": "Please log in."
        }

    error = validate_room_id(str(room_id)) or validate_booking_inputs(
        booking_date,
        start_time,
        end_time
    )

    if error:
        return {
            "success": False,
            "booking_token": None,
            "qr_code": None,
            "qr_url": None,
            "message": error
        }

    start_dt = _combine_datetime(booking_date, start_time)
    end_dt = _combine_datetime(booking_date, end_time)

    try:
        response = sc.book_room(user_id, int(room_id), start_dt, end_dt)
    except SocketError as exc:
        return {
            "success": False,
            "booking_token": None,
            "qr_code": None,
            "qr_url": None,
            "message": str(exc)
        }

    if response.get("status") == "success":
        token = response.get("token")
        qr_code = response.get("qr_code")

        qr_base_url = os.getenv(
            "MASTER_QR_BASE_URL",
            "http://10.132.47.198:5000/static/qrcodes"
        )

        return {
            "success": True,
            "booking_token": token,
            "qr_code": qr_code,
            "qr_url": f"{qr_base_url}/{qr_code}" if qr_code else None,
            "message": "Room booked successfully!"
        }

    return {
        "success": False,
        "booking_token": None,
        "qr_code": None,
        "qr_url": None,
        "message": response.get("message", "Booking failed.")
    }


def cancel_booking(booking_id, user_id):
    if not user_id:
        return {
            "success": False,
            "message": "Please log in."
        }

    try:
        response = sc.cancel_booking(int(booking_id), int(user_id))
    except SocketError as exc:
        return {
            "success": False,
            "message": str(exc)
        }

    if response.get("status") == "success":
        return {
            "success": True,
            "message": "Booking cancelled successfully."
        }

    return {
        "success": False,
        "message": response.get("message", "Cancellation failed.")
    }


def get_my_bookings(user_id):
    if not user_id:
        return {
            "success": False,
            "bookings": [],
            "message": "Please log in."
        }

    try:
        response = sc.get_my_bookings(int(user_id))
    except SocketError as exc:
        return {
            "success": False,
            "bookings": [],
            "message": str(exc)
        }

    if response.get("status") == "success":
        return {
            "success": True,
            "bookings": response.get("bookings", []),
            "message": ""
        }

    return {
        "success": False,
        "bookings": [],
        "message": response.get("message", "Failed.")
    }


def checkin_room(room_id, token):
    if not room_id or not token:
        return {
            "success": False,
            "message": "Room ID and token are required."
        }

    try:
        response = sc.validate_token(int(room_id), token.strip())
    except SocketError as exc:
        return {
            "success": False,
            "message": str(exc)
        }

    if response.get("status") == "success":
        return {
            "success": True,
            "message": "Checked in successfully!"
        }

    return {
        "success": False,
        "message": response.get("message", "Invalid or used token.")
    }


def checkout_room(room_id, user_id):
    if not user_id:
        return {
            "success": False,
            "message": "Please log in."
        }

    try:
        response = sc.checkout_room(int(room_id), int(user_id))
    except SocketError as exc:
        return {
            "success": False,
            "message": str(exc)
        }

    if response.get("status") == "success":
        return {
            "success": True,
            "message": "Room returned successfully."
        }

    return {
        "success": False,
        "message": response.get("message", "Checkout failed.")
    }


def join_waitlist(user_id, room_id, booking_date, start_time, end_time):
    if not user_id:
        return {
            "success": False,
            "position": None,
            "message": "Please log in."
        }

    start_dt = _combine_datetime(booking_date, start_time)
    end_dt = _combine_datetime(booking_date, end_time)

    try:
        response = sc.join_waitlist(int(user_id), int(room_id), start_dt, end_dt)
    except SocketError as exc:
        return {
            "success": False,
            "position": None,
            "message": str(exc)
        }

    if response.get("status") == "success":
        position = response.get("position")
        return {
            "success": True,
            "position": position,
            "message": f"Added to waitlist at position {position}."
        }

    return {
        "success": False,
        "position": None,
        "message": response.get("message", "Waitlist join failed.")
    }
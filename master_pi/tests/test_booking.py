"""
Booking tests for Nirush's Master Pi component.

These tests verify:
- booking creation
- token generation
- booking record storage
- user booking retrieval
- booking cancellation

Run from master_pi folder:
    python3 -m pytest tests/test_booking.py -v
"""

import re
import time
from datetime import datetime, timedelta

from database_utils import DatabaseUtils


def _delete_user_by_email(email):
    """Delete a temporary test user and their bookings."""
    with DatabaseUtils() as db:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("SELECT user_id FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()

        if user:
            cursor.execute("DELETE FROM bookings WHERE user_id = %s", (user["user_id"],))
            cursor.execute("DELETE FROM users WHERE user_id = %s", (user["user_id"],))
            db.connection.commit()

        cursor.close()


def _create_test_user(email, password, full_name, student_staff_id):
    """Create a temporary user and return user_id."""
    with DatabaseUtils() as db:
        db.register_user(
            email=email,
            password=password,
            full_name=full_name,
            student_staff_id=student_staff_id,
            role="user",
        )

        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("SELECT user_id FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()
        cursor.close()

    assert user is not None
    return user["user_id"]


def _get_booking_by_token(token):
    """Fetch a booking using its generated token."""
    with DatabaseUtils() as db:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT booking_id, user_id, room_id, start_time, end_time,
                   token, token_used, status
            FROM bookings
            WHERE token = %s
        """, (token,))
        booking = cursor.fetchone()
        cursor.close()

    return booking


def test_booking_creation_generates_valid_token():
    unique_id = int(time.time())
    email = f"test_booking_{unique_id}@rmit.edu.au"
    password = "BookingPassword123"
    full_name = "Booking Test User"
    student_staff_id = f"bk{unique_id}"

    _delete_user_by_email(email)
    user_id = _create_test_user(email, password, full_name, student_staff_id)

    start_time = datetime.now() + timedelta(days=3)
    end_time = start_time + timedelta(hours=1)

    with DatabaseUtils() as db:
        token = db.book_room(user_id, 1, start_time, end_time)

    assert token is not None
    assert isinstance(token, str)
    assert len(token) == 32
    assert re.fullmatch(r"[0-9a-f]{32}", token)

    booking = _get_booking_by_token(token)

    assert booking is not None
    assert booking["user_id"] == user_id
    assert booking["room_id"] == 1
    assert booking["token"] == token
    assert booking["token_used"] in (0, False)
    assert booking["status"] == "active"

    _delete_user_by_email(email)


def test_get_user_bookings_returns_created_booking():
    unique_id = int(time.time())
    email = f"test_user_bookings_{unique_id}@rmit.edu.au"
    password = "BookingPassword123"
    full_name = "User Booking List Test"
    student_staff_id = f"ubl{unique_id}"

    _delete_user_by_email(email)
    user_id = _create_test_user(email, password, full_name, student_staff_id)

    start_time = datetime.now() + timedelta(days=4)
    end_time = start_time + timedelta(hours=1)

    with DatabaseUtils() as db:
        token = db.book_room(user_id, 1, start_time, end_time)
        bookings = db.get_user_bookings(user_id)

    assert token is not None
    assert isinstance(bookings, list)
    assert any(booking.get("token") == token for booking in bookings)

    _delete_user_by_email(email)


def test_cancel_booking_changes_status_to_cancelled():
    unique_id = int(time.time())
    email = f"test_cancel_{unique_id}@rmit.edu.au"
    password = "CancelPassword123"
    full_name = "Cancel Booking Test"
    student_staff_id = f"can{unique_id}"

    _delete_user_by_email(email)
    user_id = _create_test_user(email, password, full_name, student_staff_id)

    start_time = datetime.now() + timedelta(days=5)
    end_time = start_time + timedelta(hours=1)

    with DatabaseUtils() as db:
        token = db.book_room(user_id, 1, start_time, end_time)

    booking = _get_booking_by_token(token)
    assert booking is not None

    with DatabaseUtils() as db:
        cancelled = db.cancel_booking(booking["booking_id"], user_id)

    assert cancelled is True

    updated_booking = _get_booking_by_token(token)
    assert updated_booking["status"] == "cancelled"

    _delete_user_by_email(email)


def test_cancel_non_existing_booking_returns_false():
    with DatabaseUtils() as db:
        cancelled = db.cancel_booking(99999999, 99999999)

    assert cancelled is False

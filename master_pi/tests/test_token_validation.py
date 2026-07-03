"""
Token validation tests for Nirush's Master Pi component.

These tests verify:
- fresh active booking token is accepted
- token is marked as used after validation
- the same token cannot be reused
- fake token is rejected
- cancelled booking token is rejected

Run from master_pi folder:
    python3 -m pytest tests/test_token_validation.py -v
"""

import time
from datetime import datetime, timedelta

from database_utils import DatabaseUtils


def _delete_user_by_email(email):
    """Delete temporary user and related bookings."""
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


def _create_booking_for_token_test(email_prefix):
    """Create temporary user and active booking, then return test details."""
    unique_id = int(time.time() * 1000)
    email = f"{email_prefix}_{unique_id}@rmit.edu.au"
    password = "TokenPassword123"
    full_name = "Token Validation Test User"
    student_staff_id = f"tok{unique_id}"

    _delete_user_by_email(email)
    user_id = _create_test_user(email, password, full_name, student_staff_id)

    start_time = datetime.now() + timedelta(days=6)
    end_time = start_time + timedelta(hours=1)

    with DatabaseUtils() as db:
        token = db.book_room(user_id, 1, start_time, end_time)

    assert token is not None

    return {
        "email": email,
        "user_id": user_id,
        "room_id": 1,
        "token": token,
    }


def _get_booking_by_token(token):
    """Fetch booking using token."""
    with DatabaseUtils() as db:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT booking_id, user_id, room_id, token, token_used, status
            FROM bookings
            WHERE token = %s
        """, (token,))
        booking = cursor.fetchone()
        cursor.close()

    return booking


def test_fresh_active_token_is_accepted_and_marked_used():
    details = _create_booking_for_token_test("test_valid_token")
    token = details["token"]

    with DatabaseUtils() as db:
        result = db.validate_token(details["room_id"], token)

    assert result is not None
    assert result["token"] == token
    assert result["room_id"] == details["room_id"]
    assert result["status"] == "active"

    updated_booking = _get_booking_by_token(token)

    assert updated_booking is not None
    assert updated_booking["token_used"] in (1, True)

    _delete_user_by_email(details["email"])


def test_used_token_cannot_be_reused():
    details = _create_booking_for_token_test("test_used_token")
    token = details["token"]

    with DatabaseUtils() as db:
        first_result = db.validate_token(details["room_id"], token)
        second_result = db.validate_token(details["room_id"], token)

    assert first_result is not None
    assert second_result is None

    _delete_user_by_email(details["email"])


def test_fake_token_is_rejected():
    with DatabaseUtils() as db:
        result = db.validate_token(1, "fake-token-that-does-not-exist")

    assert result is None


def test_cancelled_booking_token_is_rejected():
    details = _create_booking_for_token_test("test_cancelled_token")
    token = details["token"]

    booking = _get_booking_by_token(token)
    assert booking is not None

    with DatabaseUtils() as db:
        cancelled = db.cancel_booking(booking["booking_id"], details["user_id"])
        result = db.validate_token(details["room_id"], token)

    assert cancelled is True
    assert result is None

    _delete_user_by_email(details["email"])

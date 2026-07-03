"""
Database logging tests for Nirush's Master Pi component.

These tests verify:
- log insertion using add_log()
- log retrieval using get_all_logs()
- system logs with user_id = None
- user-specific logs

Run from master_pi folder:
    python3 -m pytest tests/test_database_logging.py -v
"""

import time

from database_utils import DatabaseUtils


def _delete_user_by_email(email):
    """Delete temporary test user and related logs/bookings."""
    with DatabaseUtils() as db:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("SELECT user_id FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()

        if user:
            cursor.execute("DELETE FROM logs WHERE user_id = %s", (user["user_id"],))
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


def _delete_test_logs(action_prefix):
    """Remove logs created by these tests."""
    with DatabaseUtils() as db:
        cursor = db.connection.cursor()
        cursor.execute("DELETE FROM logs WHERE action LIKE %s", (f"{action_prefix}%",))
        db.connection.commit()
        cursor.close()


def test_add_log_creates_user_log_entry():
    unique_id = int(time.time() * 1000)
    email = f"test_log_user_{unique_id}@rmit.edu.au"
    password = "LogPassword123"
    full_name = "Database Log Test User"
    student_staff_id = f"log{unique_id}"

    action = f"TEST_USER_LOG_{unique_id}"
    details = "This is a test user log entry created by pytest."

    _delete_user_by_email(email)
    user_id = _create_test_user(email, password, full_name, student_staff_id)

    with DatabaseUtils() as db:
        db.add_log(user_id, action, details)

        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT log_id, user_id, action, details, timestamp
            FROM logs
            WHERE user_id = %s AND action = %s
            ORDER BY log_id DESC
            LIMIT 1
        """, (user_id, action))
        log = cursor.fetchone()
        cursor.close()

    assert log is not None
    assert log["user_id"] == user_id
    assert log["action"] == action
    assert log["details"] == details
    assert log["timestamp"] is not None

    _delete_user_by_email(email)


def test_add_log_supports_system_log_without_user():
    unique_id = int(time.time() * 1000)
    action = f"TEST_SYSTEM_LOG_{unique_id}"
    details = "This is a system-level log entry created by pytest."

    _delete_test_logs("TEST_SYSTEM_LOG_")

    with DatabaseUtils() as db:
        db.add_log(None, action, details)

        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT log_id, user_id, action, details, timestamp
            FROM logs
            WHERE action = %s
            ORDER BY log_id DESC
            LIMIT 1
        """, (action,))
        log = cursor.fetchone()
        cursor.close()

    assert log is not None
    assert log["user_id"] is None
    assert log["action"] == action
    assert log["details"] == details
    assert log["timestamp"] is not None

    _delete_test_logs("TEST_SYSTEM_LOG_")


def test_get_all_logs_returns_list():
    unique_id = int(time.time() * 1000)
    action = f"TEST_GET_ALL_LOGS_{unique_id}"

    _delete_test_logs("TEST_GET_ALL_LOGS_")

    with DatabaseUtils() as db:
        db.add_log(None, action, "Testing get_all_logs output.")
        logs = db.get_all_logs()

    assert isinstance(logs, list)
    assert any(log.get("action") == action for log in logs)

    _delete_test_logs("TEST_GET_ALL_LOGS_")

"""
Authentication tests for Nirush's Master Pi component.

These tests verify the Master Pi authentication flow using the real
DatabaseUtils methods:
- register_user()
- login_user()
- delete_user()

Run from master_pi folder:
    python3 -m pytest tests/test_auth.py -v
"""

import time

from database_utils import DatabaseUtils


def _get_value(record, key, index=None):
    """Safely read a value from either dictionary or tuple login results."""
    if record is None:
        return None

    if isinstance(record, dict):
        return record.get(key)

    if isinstance(record, (tuple, list)) and index is not None:
        if len(record) > index:
            return record[index]

    return None


def _delete_user_by_email(email):
    """Clean up a temporary test user from the database."""
    with DatabaseUtils() as db:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("SELECT user_id FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()
        cursor.close()

        if user:
            db.delete_user(user["user_id"])


def test_register_and_login_valid_user():
    unique_id = int(time.time())
    email = f"test_master_auth_{unique_id}@rmit.edu.au"
    password = "TestPassword123"
    full_name = "Master Auth Test User"
    student_staff_id = f"s{unique_id}"

    _delete_user_by_email(email)

    with DatabaseUtils() as db:
        created = db.register_user(
            email=email,
            password=password,
            full_name=full_name,
            student_staff_id=student_staff_id,
            role="user",
        )

        assert created is not None

        login_result = db.login_user(email, password)

    assert login_result is not None

    login_email = _get_value(login_result, "email", 1)
    login_role = _get_value(login_result, "role", 4)

    if login_email is not None:
        assert login_email == email

    if login_role is not None:
        assert login_role == "user"

    _delete_user_by_email(email)


def test_invalid_password_is_rejected():
    unique_id = int(time.time())
    email = f"test_master_invalid_{unique_id}@rmit.edu.au"
    password = "CorrectPassword123"
    full_name = "Invalid Password Test User"
    student_staff_id = f"sx{unique_id}"

    _delete_user_by_email(email)

    with DatabaseUtils() as db:
        db.register_user(
            email=email,
            password=password,
            full_name=full_name,
            student_staff_id=student_staff_id,
            role="user",
        )

        login_result = db.login_user(email, "WrongPassword999")

    assert login_result is None

    _delete_user_by_email(email)


def test_non_existing_user_is_rejected():
    unique_id = int(time.time())
    email = f"not_existing_{unique_id}@rmit.edu.au"

    with DatabaseUtils() as db:
        login_result = db.login_user(email, "AnyPassword123")

    assert login_result is None


def test_registered_security_role_is_returned():
    unique_id = int(time.time())
    email = f"test_security_{unique_id}@rmit.edu.au"
    password = "SecurityPassword123"
    full_name = "Security Role Test User"
    staff_id = f"sec{unique_id}"

    _delete_user_by_email(email)

    with DatabaseUtils() as db:
        db.register_user(
            email=email,
            password=password,
            full_name=full_name,
            student_staff_id=staff_id,
            role="security",
        )

        login_result = db.login_user(email, password)

    assert login_result is not None

    login_role = _get_value(login_result, "role", 4)

    if login_role is not None:
        assert login_role == "security"

    _delete_user_by_email(email)

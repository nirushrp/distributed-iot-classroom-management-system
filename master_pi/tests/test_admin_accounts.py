"""
Admin and security account management tests for Nirush's Master Pi component.

These tests verify:
- users can be retrieved by get_all_users()
- security staff account can be registered and logged in
- user roles are stored correctly
- delete_user() removes a temporary account

Run from master_pi folder:
    python3 -m pytest tests/test_admin_accounts.py -v
"""

import time

from database_utils import DatabaseUtils


def _delete_user_by_email(email):
    """Delete temporary test user and related records."""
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


def _get_user_by_email(email):
    with DatabaseUtils() as db:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT user_id, email, full_name, student_staff_id, role
            FROM users
            WHERE email = %s
        """, (email,))
        user = cursor.fetchone()
        cursor.close()

    return user


def test_get_all_users_returns_list():
    with DatabaseUtils() as db:
        users = db.get_all_users()

    assert isinstance(users, list)


def test_security_account_can_be_registered_and_logged_in():
    unique_id = int(time.time() * 1000)
    email = f"test_security_account_{unique_id}@rmit.edu.au"
    password = "SecurityAccount123"
    full_name = "Security Account Test"
    staff_id = f"staff{unique_id}"

    _delete_user_by_email(email)

    with DatabaseUtils() as db:
        created = db.register_user(
            email=email,
            password=password,
            full_name=full_name,
            student_staff_id=staff_id,
            role="security",
        )
        login_result = db.login_user(email, password)

    assert created is not None
    assert login_result is not None

    user = _get_user_by_email(email)

    assert user is not None
    assert user["email"] == email
    assert user["role"] == "security"

    _delete_user_by_email(email)


def test_user_role_is_stored_correctly():
    unique_id = int(time.time() * 1000)
    email = f"test_role_user_{unique_id}@rmit.edu.au"
    password = "RolePassword123"
    full_name = "Role Test User"
    student_id = f"role{unique_id}"

    _delete_user_by_email(email)

    with DatabaseUtils() as db:
        db.register_user(
            email=email,
            password=password,
            full_name=full_name,
            student_staff_id=student_id,
            role="user",
        )

    user = _get_user_by_email(email)

    assert user is not None
    assert user["role"] == "user"

    _delete_user_by_email(email)


def test_delete_user_removes_temporary_account():
    unique_id = int(time.time() * 1000)
    email = f"test_delete_user_{unique_id}@rmit.edu.au"
    password = "DeletePassword123"
    full_name = "Delete User Test"
    student_id = f"del{unique_id}"

    _delete_user_by_email(email)

    with DatabaseUtils() as db:
        db.register_user(
            email=email,
            password=password,
            full_name=full_name,
            student_staff_id=student_id,
            role="user",
        )

    user = _get_user_by_email(email)

    assert user is not None

    with DatabaseUtils() as db:
        deleted = db.delete_user(user["user_id"])

    assert deleted is True

    user_after_delete = _get_user_by_email(email)

    assert user_after_delete is None

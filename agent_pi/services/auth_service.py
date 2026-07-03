# =============================================================
# services/auth_service.py — Authentication Business Logic
# COSC2674/COSC2755 PIoT Group Assignment
# =============================================================

import logging

import socket_client as sc
from utils.validators import validate_registration

logger = logging.getLogger(__name__)

# Make the exception reference safe even if the module is stale during startup.
SocketError = getattr(sc, "SocketError", Exception)


def register(full_name: str, email: str,
             password: str, student_staff_id: str) -> dict:
    """
    Register a new user via Master Pi socket.

    Spec: form collects full_name, email, password, student_staff_id.
    Master Pi validates and stores in remote MySQL database.
    """
    error = validate_registration(
        full_name.strip(),
        email.strip().lower(),
        password,
        student_staff_id.strip(),
    )
    if error:
        return {"success": False, "message": error}

    try:
        response = sc.register_user(
            full_name=full_name.strip(),
            email=email.strip().lower(),
            password=password,
            student_staff_id=student_staff_id.strip(),
        )
    except SocketError as exc:
        logger.error("Register socket error: %s", exc)
        return {"success": False, "message": f"Cannot reach Master Pi: {exc}"}

    if response.get("status") == "success":
        logger.info("User registered: %s", email)
        return {"success": True, "message": "Registration successful! Please log in."}

    return {
        "success": False,
        "message": response.get("message", "Registration failed."),
    }


def login(email: str, password: str) -> dict:
    """
    Authenticate with Master Pi.
    Returns user_id, full_name, role from Master Pi DB.
    No JWT — Agent Pi stores user_id in Flask session.
    """
    if not email or not password:
        return {
            "success": False,
            "message": "Email and password are required.",
            "user_id": None,
            "full_name": None,
            "role": None,
            "email": None,
        }

    try:
        response = sc.login_user(
            email=email.strip().lower(),
            password=password,
        )
    except SocketError as exc:
        logger.error("Login socket error: %s", exc)
        return {
            "success": False,
            "message": str(exc),
            "user_id": None,
            "full_name": None,
            "role": None,
            "email": None,
        }

    if response.get("status") == "success":
        user_id = response.get("user_id")
        full_name = response.get("full_name", email)
        role = response.get("role", "user")

        logger.info("Login: %s role=%s user_id=%s", email, role, user_id)
        return {
            "success": True,
            "message": "Login successful.",
            "user_id": user_id,
            "full_name": full_name,
            "role": role,
            "email": email.strip().lower(),
        }

    return {
        "success": False,
        "message": response.get("message", "Invalid email or password."),
        "user_id": None,
        "full_name": None,
        "role": None,
        "email": None,
    }


def logout() -> dict:
    """Clear local session. No socket call needed."""
    return {"success": True, "message": "Logged out successfully."}

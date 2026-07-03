# =============================================================
# utils/validators.py — All Input Validation Functions
# =============================================================

import re
from datetime import datetime, date
from typing import Optional


# Registration 

def validate_full_name(full_name: str) -> Optional[str]:
    if not full_name or len(full_name.strip()) < 2:
        return "Full name must be at least 2 characters."
    return None


def validate_email(email: str) -> Optional[str]:
    pattern = r"^[\w.+\-]+@[\w\-]+(\.[\w\-]+)+$"
    if not email or not re.match(pattern, email.strip()):
        return "Invalid email address."
    return None


def validate_password(password: str) -> Optional[str]:
    if not password or len(password) < 8:
        return "Password must be at least 8 characters."
    if not any(c.isdigit() for c in password):
        return "Password must contain at least one digit."
    return None


def validate_student_id(student_id: str) -> Optional[str]:
    if not student_id or not re.match(r"^[A-Za-z0-9]{5,12}$", student_id):
        return "Student/Staff ID must be 5–12 alphanumeric characters."
    return None


def validate_registration(full_name: str, email: str,
                           password: str, student_id: str) -> Optional[str]:
    """
    Validate all registration fields.
    Returns the first error found, or None if all valid.
    """
    for fn, val in [
        (validate_full_name, full_name),
        (validate_email,     email),
        (validate_password,  password),
        (validate_student_id, student_id),
    ]:
        err = fn(val)
        if err:
            return err
    return None


# Booking 

def validate_date(booking_date: str) -> Optional[str]:
    try:
        parsed = datetime.strptime(booking_date, "%Y-%m-%d").date()
    except ValueError:
        return "Invalid date format. Use YYYY-MM-DD."
    if parsed < date.today():
        return "Cannot book a room in the past."
    return None


def validate_time_format(time_str: str) -> Optional[str]:
    try:
        datetime.strptime(time_str, "%H:%M")
    except ValueError:
        return f"Invalid time format '{time_str}'. Use HH:MM."
    return None


def validate_time_slot(start_time: str, end_time: str) -> Optional[str]:
    try:
        start = datetime.strptime(start_time, "%H:%M")
        end   = datetime.strptime(end_time,   "%H:%M")
    except ValueError:
        return "Invalid time format. Use HH:MM."
    if end <= start:
        return "End time must be after start time."
    if (end - start).seconds // 60 < 30:
        return "Minimum booking duration is 30 minutes."
    return None


def validate_booking_inputs(booking_date: str,
                             start_time: str,
                             end_time: str) -> Optional[str]:
    """Validate all booking time fields. Returns first error or None."""
    return (
        validate_date(booking_date)
        or validate_time_format(start_time)
        or validate_time_format(end_time)
        or validate_time_slot(start_time, end_time)
    )


# Misc 

def validate_room_id(room_id: str) -> Optional[str]:
    if not room_id or not room_id.strip():
        return "Room ID is required."
    return None


def validate_fault_description(description: str) -> Optional[str]:
    if not description or len(description.strip()) < 5:
        return "Please provide a fault description (minimum 5 characters)."
    return None

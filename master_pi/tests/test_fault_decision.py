"""
Fault and room status decision tests for Nirush's Master Pi component.

These tests verify:
- room status can be changed to Available, In Use, Maintenance, and Fault
- room environment values can be updated
- invalid room status is rejected by the database enum

Run from master_pi folder:
    python3 -m pytest tests/test_fault_decision.py -v
"""

import pytest

from database_utils import DatabaseUtils


ROOM_ID = 1
VALID_STATUSES = ["Available", "In Use", "Maintenance", "Fault"]


def _get_room(room_id=ROOM_ID):
    """Fetch one room row from the database."""
    with DatabaseUtils() as db:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT room_id, room_name, status, temperature, humidity, pressure
            FROM rooms
            WHERE room_id = %s
        """, (room_id,))
        room = cursor.fetchone()
        cursor.close()

    return room


def _restore_room(original_room):
    """Restore room status and environment after a test."""
    if not original_room:
        return

    with DatabaseUtils() as db:
        db.update_room_status(original_room["room_id"], original_room["status"])
        db.update_room_environment(
            original_room["room_id"],
            original_room["temperature"],
            original_room["humidity"],
            original_room["pressure"],
        )


def test_room_status_can_be_set_to_available():
    original_room = _get_room()

    try:
        with DatabaseUtils() as db:
            db.update_room_status(ROOM_ID, "Available")

        room = _get_room()

        assert room is not None
        assert room["status"] == "Available"

    finally:
        _restore_room(original_room)


def test_room_status_can_be_set_to_in_use():
    original_room = _get_room()

    try:
        with DatabaseUtils() as db:
            db.update_room_status(ROOM_ID, "In Use")

        room = _get_room()

        assert room is not None
        assert room["status"] == "In Use"

    finally:
        _restore_room(original_room)


def test_room_status_can_be_set_to_maintenance():
    original_room = _get_room()

    try:
        with DatabaseUtils() as db:
            db.update_room_status(ROOM_ID, "Maintenance")

        room = _get_room()

        assert room is not None
        assert room["status"] == "Maintenance"

    finally:
        _restore_room(original_room)


def test_room_status_can_be_set_to_fault():
    original_room = _get_room()

    try:
        with DatabaseUtils() as db:
            db.update_room_status(ROOM_ID, "Fault")

        room = _get_room()

        assert room is not None
        assert room["status"] == "Fault"

    finally:
        _restore_room(original_room)


def test_all_valid_room_statuses_are_supported():
    original_room = _get_room()

    try:
        for status in VALID_STATUSES:
            with DatabaseUtils() as db:
                db.update_room_status(ROOM_ID, status)

            room = _get_room()

            assert room is not None
            assert room["status"] == status

    finally:
        _restore_room(original_room)


def test_room_environment_can_be_updated():
    original_room = _get_room()

    try:
        test_temperature = 31.25
        test_humidity = 48.50
        test_pressure = 1019.75

        with DatabaseUtils() as db:
            db.update_room_environment(
                ROOM_ID,
                test_temperature,
                test_humidity,
                test_pressure,
            )

        room = _get_room()

        assert room is not None
        assert round(float(room["temperature"]), 2) == test_temperature
        assert round(float(room["humidity"]), 2) == test_humidity
        assert round(float(room["pressure"]), 2) == test_pressure

    finally:
        _restore_room(original_room)


def test_invalid_room_status_is_rejected():
    original_room = _get_room()

    try:
        with pytest.raises(Exception):
            with DatabaseUtils() as db:
                db.update_room_status(ROOM_ID, "InvalidStatus")

    finally:
        _restore_room(original_room)

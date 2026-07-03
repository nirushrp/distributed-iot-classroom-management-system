import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from room_state import RoomState


def test_initial_status_is_available():
    room = RoomState()
    assert room.get_status() == "Available"


def test_set_in_use():
    room = RoomState()
    room.set_in_use()
    assert room.get_status() == "In Use"


def test_set_maintenance():
    room = RoomState()
    room.set_maintenance()
    assert room.get_status() == "Maintenance"


def test_set_fault():
    room = RoomState()
    room.set_fault()
    assert room.get_status() == "Fault"


def test_set_available_after_fault():
    room = RoomState()
    room.set_fault()
    room.set_available()
    assert room.get_status() == "Available"

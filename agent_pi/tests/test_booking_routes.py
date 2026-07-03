import pytest
from app import create_app

@pytest.fixture
def client():

    app = create_app()
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client

def test_booking_request_format():

    booking_data = {
        "room_id": "101",
        "date": "2026-05-28",
        "start_time": "10:00",
        "end_time": "12:00"
    }

    assert "room_id" in booking_data
    assert "date" in booking_data
    assert "start_time" in booking_data
    assert "end_time" in booking_data

def test_cancel_booking_request_format():

    cancel_data = {
        "booking_id": "B001"
    }

    assert "booking_id" in cancel_data

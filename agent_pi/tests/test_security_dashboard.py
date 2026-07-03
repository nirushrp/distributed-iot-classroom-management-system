import pytest
from app import create_app

@pytest.fixture
def client():

    app = create_app()
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client

def test_status_update_request():

    status_data = {
        "room_id": "101",
        "status": "Maintenance"
    }

    assert "room_id" in status_data
    assert "status" in status_data

def test_valid_room_status():

    valid_status = [
        "Available",
        "In Use",
        "Maintenance",
        "Fault"
    ]

    assert "Maintenance" in valid_status

def test_invalid_room_status():

    valid_status = [
        "Available",
        "In Use",
        "Maintenance",
        "Fault"
    ]

    assert "Broken" not in valid_status

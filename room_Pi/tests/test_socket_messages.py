import sys
import os
from unittest.mock import patch, MagicMock
import json

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from room_socket_client import send_message


def fake_socket_response(response_data):
    fake_socket = MagicMock()
    fake_socket.recv.return_value = json.dumps(response_data).encode()
    return fake_socket


@patch("socket.socket")
def test_validate_token_message_format(mock_socket):
    fake = fake_socket_response({"valid": True, "message": "Token accepted"})
    mock_socket.return_value = fake

    send_message("VALIDATE_TOKEN:abc123")

    sent_data = fake.send.call_args[0][0]
    sent_json = json.loads(sent_data.decode())

    assert sent_json["action"] == "validate_token"
    assert sent_json["room_id"] == 1
    assert sent_json["token"] == "abc123"


@patch("socket.socket")
def test_room_status_message_format(mock_socket):
    fake = fake_socket_response({"status": "ok"})
    mock_socket.return_value = fake

    send_message("ROOM_STATUS:In Use")

    sent_data = fake.send.call_args[0][0]
    sent_json = json.loads(sent_data.decode())

    assert sent_json["action"] == "update_room_status"
    assert sent_json["room_id"] == 1
    assert sent_json["new_status"] == "In Use"


@patch("socket.socket")
def test_room_anomaly_message_format(mock_socket):
    fake = fake_socket_response({"status": "ok"})
    mock_socket.return_value = fake

    send_message("ROOM_ANOMALY:High temperature")

    sent_data = fake.send.call_args[0][0]
    sent_json = json.loads(sent_data.decode())

    assert sent_json["action"] == "report_fault"
    assert sent_json["room_id"] == 1
    assert sent_json["user_id"] is None


@patch("socket.socket")
def test_socket_returns_master_response(mock_socket):
    fake = fake_socket_response({"valid": True, "message": "Token accepted"})
    mock_socket.return_value = fake

    response = send_message("VALIDATE_TOKEN:abc123")

    assert response["valid"] is True
    assert response["message"] == "Token accepted"

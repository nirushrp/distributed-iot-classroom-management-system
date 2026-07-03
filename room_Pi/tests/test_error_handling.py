import sys
import os
from unittest.mock import patch
import socket

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from room_socket_client import send_message


@patch("socket.socket")
def test_master_pi_connection_failure(mock_socket):
    mock_socket.side_effect = socket.error("Connection failed")

    response = send_message("VALIDATE_TOKEN:test123")

    assert "not connected" in str(response).lower()


@patch("socket.socket")
def test_socket_timeout(mock_socket):
    mock_socket.side_effect = socket.timeout("Timed out")

    response = send_message("ROOM_STATUS:Fault")

    assert "not connected" in str(response).lower()


@patch("socket.socket")
def test_invalid_socket_response(mock_socket):
    fake_socket = mock_socket.return_value
    fake_socket.recv.return_value = b"INVALID_JSON"

    response = send_message("ROOM_STATUS:Available")

    assert response is not None


import socket
import json

MASTER_IP = "10.132.47.198"
PORT = 65432

def send_message(action_data):
    try:
        if isinstance(action_data, str):
            parts = action_data.split(":")
            if parts[0] == "ROOM_STATUS":
                action_data = {"action": "update_room_status", "room_id": 1, "new_status": parts[1]}
            elif parts[0] == "VALIDATE_TOKEN":
                action_data = {"action": "validate_token", "room_id": 1, "token": parts[1]}
            elif parts[0] == "ROOM_ANOMALY":
                action_data = {"action": "report_fault", "room_id": 1, "user_id": None}
            else:
                action_data = {"action": "unknown", "message": action_data}
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client.settimeout(25)
        client.connect((MASTER_IP, PORT))
        client.send(json.dumps(action_data).encode())
        response = json.loads(client.recv(4096).decode())
        client.close()

        # Return the full Master Pi response so Room Pi can reliably check
        # both status and message fields during token validation.
        return response
    except Exception as error:
        return "Master Pi not connected: " + str(error)
def send_request(action_data):
    """
    Send a structured request to Master Pi and return the full JSON response.
    Used when Room Pi needs detailed data such as today's bookings.
    """
    try:
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client.settimeout(25)
        client.connect((MASTER_IP, PORT))
        client.send(json.dumps(action_data).encode())

        raw = client.recv(8192).decode()
        client.close()

        return json.loads(raw)

    except Exception as error:
        return {
            "status": "error",
            "message": "Master Pi not connected: " + str(error)
        }

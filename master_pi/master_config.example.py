"""
Example configuration for Group 24 Master Pi.

Copy this file as master_config.py and fill in the real values
on the Master Pi before running the demo.
"""

MASTER_HOST = "0.0.0.0"
MASTER_WEB_PORT = 5000

SOCKET_HOST = "0.0.0.0"
SOCKET_PORT = 65432

MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883

MASTER_PI_IP = "<MASTER_PI_IP>"
MASTER_QR_BASE_URL = f"http://{MASTER_PI_IP}:5000/static/qrcodes"

ROOM_PI_URLS = {
    1: "http://<ROOM_PI_IP>:5001",
}

DB_HOST = "<DATABASE_HOST>"
DB_USER = "<DATABASE_USER>"
DB_PASSWORD = "<DATABASE_PASSWORD>"
DB_NAME = "<DATABASE_NAME>"

SECRET_KEY = "replace_this_with_a_local_secret"

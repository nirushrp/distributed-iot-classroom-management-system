# =============================================================
# config.py — Agent Pi Configuration
# =============================================================

import os

# ── Master Pi Socket ──────────────────────────────────────────
MASTER_PI_HOST = os.getenv("MASTER_PI_HOST", "10.132.47.198")
MASTER_PI_PORT = int(os.getenv("MASTER_PI_PORT", "65432"))
SOCKET_TIMEOUT = int(os.getenv("SOCKET_TIMEOUT", "10"))
SOCKET_BUFFER = int(os.getenv("SOCKET_BUFFER", "4096"))

# ── MQTT Broker ───────────────────────────────────────────────
MQTT_BROKER = os.getenv("MQTT_BROKER", "broker.hivemq.com")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_CLIENT_ID = os.getenv("MQTT_CLIENT_ID", "agent_pi")

MQTT_TOPIC_ALERTS = "piot/classroom/alerts"
MQTT_TOPIC_SECURITY = "piot/classroom/security"
MQTT_TOPIC_ROOM_STATUS = "piot/classroom/room_status"
MQTT_TOPIC_ADMIN = "piot/classroom/admin"

# ── Flask Session ─────────────────────────────────────────────
SECRET_KEY = os.getenv("FLASK_SECRET", "agent-pi-flask-secret-2026")

# JWT support for tests/utilities
JWT_SECRET = os.getenv("JWT_SECRET", SECRET_KEY)
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
TOKEN_EXPIRY_HOURS = int(os.getenv("TOKEN_EXPIRY_HOURS", "12"))

# ── Flask Web UI ──────────────────────────────────────────────
UI_HOST = os.getenv("UI_HOST", "10.132.44.210")
UI_PORT = int(os.getenv("UI_PORT", "5000"))
# ── Role constants ────────────────────────────────────────────
ROLE_USER = "user"
ROLE_SECURITY = "security"
ROLE_ADMIN = "admin"

# ── Room statuses ─────────────────────────────────────────────
ROOM_AVAILABLE = "Available"
ROOM_IN_USE = "In Use"
ROOM_MAINTENANCE = "Maintenance"
ROOM_FAULT = "Fault"
VALID_STATUSES = [ROOM_AVAILABLE, ROOM_IN_USE, ROOM_MAINTENANCE, ROOM_FAULT]

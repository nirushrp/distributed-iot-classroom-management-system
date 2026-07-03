import json
import threading
import time
import datetime

import paho.mqtt.client as mqtt
from flask import Flask, jsonify, render_template, request

from room_logger import log_event
from room_predictor import AnomalyDetector, OccupancyPredictor
from room_qr import QRScanner
from room_sensehat import RoomSensor
from room_socket_client import send_message, send_request
from room_state import RoomState


app = Flask(__name__)

sensor = RoomSensor()
room = RoomState()

TEMP_FAULT_LIMIT = 35.0
ROOM_ID = 1
ROOM_NAME = "A101"

MASTER_IP = "10.132.47.198"
ROOM_PI_PORT = 5001

latest_data = {"temperature": 0.0, "humidity": 0.0, "pressure": 0.0}
last_published_status = {"value": None}


# =============================================================================
# AI Enhancement 1 & 2 — Anomaly Detection + Occupancy Prediction
# =============================================================================
anomaly_detector = AnomalyDetector()
predictor = None


def _init_predictor():
    global predictor
    log_event("OccupancyPredictor training started...")
    predictor = OccupancyPredictor()
    log_event("OccupancyPredictor ready")


threading.Thread(target=_init_predictor, daemon=True, name="PredictorInit").start()

ai_state = {
    "prediction": {
        "probability": 0.0,
        "will_be_used": False,
        "next_hour": "--:--",
        "confidence": "Low",
    },
    "anomaly": {
        "is_anomaly": False,
        "score": 0.0,
        "message": "Warming up...",
    },
    "daily_forecast": [],
}


# =============================================================================
# QR Enhancement 3 — QR Scanner
# =============================================================================
today_bookings = []

qr_state = {
    "last_token": None,
    "last_result": None,
    "last_time": None,
}

accepted_tokens = set()
qr_scanner = QRScanner()


def _now_time():
    return datetime.datetime.now().strftime("%H:%M:%S")


def _master_response_is_success(response):
    """
    Accept both old and new Master Pi response formats.

    Possible valid responses:
    - {"status": "success", "message": "..."}
    - {"valid": true}
    - "Token valid"
    - "success"
    """
    if response is True:
        return True

    if isinstance(response, dict):
        status = str(response.get("status", "")).lower()
        message = str(response.get("message", "")).lower()
        valid = response.get("valid")

        return (
            status == "success"
            or valid is True
            or "token valid" in message
            or "access granted" in message
        )

    text = str(response).strip().lower()

    return (
        text in ("valid", "accepted", "success", "token valid")
        or "token valid" in text
        or "access granted" in text
        or "status': 'success" in text
        or '"status": "success' in text
        or '"valid": true' in text
        or "'valid': true" in text
    )


def _send_status_to_master(status):
    """
    Send a real status event to Master Pi.

    Important: send a dict directly, not json.dumps(...). This avoids the
    socket client wrapping the request as action='unknown'.
    """
    return send_message({
        "action": "update_room_status",
        "room_id": ROOM_ID,
        "new_status": status,
        "user_id": 0,
    })


def _on_qr_success(token):
    token = str(token).strip()
    accepted_tokens.add(token)

    qr_state.update({
        "last_token": token,
        "last_result": "accepted",
        "last_time": _now_time(),
    })

    _apply_status("In Use")

    response = _send_status_to_master("In Use")
    log_event(f"QR accepted — token {token} — room set to In Use | Master response: {response}")

    threading.Thread(target=_qr_flash, args=(True,), daemon=True).start()


def _on_qr_failure(token):
    token = str(token).strip()

    # One-time tokens become used after a successful validation.
    # If the same accepted token is scanned or submitted again, do not overwrite
    # the accepted UI state with "Token rejected".
    if token in accepted_tokens:
        qr_state.update({
            "last_token": token,
            "last_result": "accepted",
            "last_time": _now_time(),
        })
        _apply_status("In Use")
        log_event(f"Duplicate QR ignored — token already accepted this session: {token}")
        return

    qr_state.update({
        "last_token": token,
        "last_result": "rejected",
        "last_time": _now_time(),
    })

    log_event(f"QR rejected — token {token}")
    threading.Thread(target=_qr_flash, args=(False,), daemon=True).start()


qr_scanner.set_on_success(_on_qr_success)
qr_scanner.set_on_failure(_on_qr_failure)


# =============================================================================
# MQTT Subscriber — receives status changes broadcast by Master Pi
# =============================================================================
MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883


def _on_mqtt_connect(client, userdata, flags, rc):
    if rc == 0:
        client.subscribe("piot/classroom/room_status")
        client.subscribe("piot/classroom/alerts")
        log_event("MQTT subscriber connected and subscribed")
    else:
        log_event(f"MQTT subscriber connection failed rc={rc}")


def _on_mqtt_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
        log_event(f"MQTT received [{msg.topic}]: {payload}")

        if msg.topic == "piot/classroom/room_status":
            room_name = payload.get("room_name", "")
            room_id = payload.get("room_id")
            new_status = payload.get("new_status", "")

            same_room = room_name == ROOM_NAME or str(room_id) == str(ROOM_ID)

            if same_room and new_status:
                _apply_status(new_status)
                log_event(f"MQTT: room status updated to {new_status} by Master Pi")

        elif msg.topic == "piot/classroom/alerts":
            log_event(f"MQTT alert: {payload.get('message', '')}")

    except Exception as e:
        log_event(f"MQTT message parse error: {e}")


try:
    mqtt_client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION1,
        client_id=f"room_pi_{ROOM_NAME}"
    )
except AttributeError:
    mqtt_client = mqtt.Client(client_id=f"room_pi_{ROOM_NAME}")

mqtt_client.on_connect = _on_mqtt_connect
mqtt_client.on_message = _on_mqtt_message


def _start_mqtt():
    try:
        mqtt_client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
        mqtt_client.loop_start()
        log_event("MQTT subscriber started")
    except Exception as e:
        log_event(f"MQTT subscriber start failed (non-fatal): {e}")


# =============================================================================
# Helpers
# =============================================================================
def _refresh_today_bookings():
    global today_bookings

    try:
        response = send_request({
            "action": "get_room_info",
            "room_id": ROOM_ID,
        })

        if isinstance(response, dict) and response.get("status") == "success":
            today_bookings = response.get("today_bookings", [])
            log_event("Today's bookings refreshed from Master Pi")
        else:
            log_event("Could not refresh today's bookings: " + str(response))

    except Exception as e:
        log_event("Today's bookings refresh failed: " + str(e))


def _force_led_colour(status):
    """
    Direct fallback for real Sense HAT LED matrix.

    This fixes the issue where the portal status changes but the LED matrix
    does not visibly change.
    """
    colours = {
        "Available": (0, 80, 0),
        "In Use": (255, 120, 0),
        "Maintenance": (0, 60, 255),
        "Fault": (255, 0, 0),
    }

    colour = colours.get(status)

    if colour is None:
        return

    try:
        if hasattr(sensor, "sense") and sensor.sense is not None:
            sensor.sense.clear(colour)
            log_event(f"Sense HAT LED matrix forced to {status}")
    except Exception as e:
        log_event(f"Sense HAT direct LED fallback failed for {status}: {e}")


def _apply_status(status):
    """
    Update RoomState and Sense HAT together.
    """
    status_map = {
        "Available": (room.set_available, sensor.show_available),
        "In Use": (room.set_in_use, sensor.show_in_use),
        "Maintenance": (room.set_maintenance, sensor.show_maintenance),
        "Fault": (room.set_fault, sensor.show_fault_warning),
    }

    if status not in status_map:
        log_event(f"Unknown room status ignored: {status}")
        return

    state_func, display_func = status_map[status]

    try:
        state_func()
    except Exception as e:
        log_event(f"RoomState update failed for {status}: {e}")

    try:
        display_func()
    except Exception as e:
        log_event(f"Sense HAT wrapper display failed for {status}: {e}")

    _force_led_colour(status)


def _sync_status_to_master(status):
    """
    Sync only real status events to Master Pi.
    Do not call this continuously from the sensor loop.
    """
    try:
        response = _send_status_to_master(status)
        log_event(f"Status synced to Master Pi → {status} | Response: {response}")
    except Exception as e:
        log_event(f"Status sync to Master Pi failed: {e}")

    _publish_status_to_agent(status)


def _publish_status_to_agent(status):
    try:
        if last_published_status.get("value") == status:
            return

        last_published_status["value"] = status
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

        status_payload = {
            "type": "room_status_change",
            "room_name": ROOM_NAME,
            "room_id": ROOM_ID,
            "new_status": status,
            "timestamp": timestamp,
        }

        mqtt_client.publish(
            "piot/classroom/room_status",
            json.dumps(status_payload),
            qos=1,
        )

        log_event(f"MQTT room status published → {status}")

        if status == "Fault":
            fault_payload = {
                "type": "fault",
                "room_name": ROOM_NAME,
                "room_id": ROOM_ID,
                "new_status": "Fault",
                "message": "FAULT: Room " + ROOM_NAME + " requires inspection",
                "timestamp": timestamp,
            }

            mqtt_client.publish("piot/classroom/security", json.dumps(fault_payload), qos=1)
            mqtt_client.publish("piot/classroom/alerts", json.dumps(fault_payload), qos=1)

            log_event("MQTT fault notification published to Agent Pi")

    except Exception as e:
        log_event(f"MQTT Agent status publish failed: {e}")


def _restore_sensehat():
    _apply_status(room.get_status())


def _qr_flash(success):
    colour = (0, 255, 100) if success else (255, 0, 0)
    flashes = 3 if success else 2

    try:
        for _ in range(flashes):
            if hasattr(sensor, "sense") and sensor.sense is not None:
                sensor.sense.clear(colour)
            time.sleep(0.25)

            if hasattr(sensor, "sense") and sensor.sense is not None:
                sensor.sense.clear((0, 0, 0))
            time.sleep(0.2)
    except Exception as e:
        log_event(f"QR LED flash failed: {e}")

    _restore_sensehat()


def _show_occupancy_on_sensehat(forecast):
    # Do not temporarily overwrite important live statuses.
    if room.get_status() in ("In Use", "Fault", "Maintenance"):
        return

    try:
        pixels = [(0, 0, 0)] * 64

        for col, slot in enumerate(forecast[:8]):
            prob = slot["probability"]
            br = int(prob * 255)
            colour = (0, br, 0) if prob >= 0.6 else (br, br, 0) if prob >= 0.3 else (0, 0, br)
            rows_lit = max(1, int(prob * 8))

            for row in range(8):
                if row >= (8 - rows_lit):
                    pixels[row * 8 + col] = colour

        if hasattr(sensor, "sense") and sensor.sense is not None:
            sensor.sense.set_pixels(pixels)
            time.sleep(3)

    except Exception as e:
        log_event(f"Occupancy Sense HAT display failed: {e}")

    _restore_sensehat()


# =============================================================================
# Sensor loop — runs every 10 seconds
# =============================================================================
def sensor_loop():
    prediction_tick = 0
    environment_tick = 0

    while True:
        data = sensor.get_readings()
        latest_data.update(data)

        log_event(
            f"Sensor — Temp:{data['temperature']}C "
            f"Hum:{data['humidity']}% Pres:{data['pressure']}hPa"
        )

        if data["temperature"] > TEMP_FAULT_LIMIT:
            if room.get_status() == "Maintenance":
                log_event("High temperature detected, but Maintenance override is active")
            else:
                if room.get_status() != "Fault":
                    _apply_status("Fault")
                    log_event("Auto-Fault — temperature exceeded limit")

                _sync_status_to_master("Fault")

        anomaly_result = anomaly_detector.update(
            data["temperature"],
            data["humidity"],
            data["pressure"],
        )

        ai_state["anomaly"] = anomaly_result

        if anomaly_result["is_anomaly"]:
            log_event(f"ANOMALY: {anomaly_result['message']}")
            send_message({
                "action": "log_anomaly",
                "room_id": ROOM_ID,
                "message": anomaly_result["message"],
            })

        prediction_tick += 1

        if prediction_tick >= 6 and predictor is not None:
            prediction_tick = 0
            ai_state["prediction"] = predictor.predict_next_hour()
            ai_state["daily_forecast"] = predictor.get_daily_forecast()

            log_event(
                f"Prediction: {ai_state['prediction']['probability']:.0%} "
                f"at {ai_state['prediction']['next_hour']}"
            )

            if room.get_status() == "Available":
                threading.Thread(
                    target=_show_occupancy_on_sensehat,
                    args=(ai_state["daily_forecast"],),
                    daemon=True,
                ).start()

        environment_tick += 1

        if environment_tick >= 6:
            environment_tick = 0

            send_message({
                "action": "update_environment",
                "room_id": ROOM_ID,
                "temperature": float(data["temperature"]),
                "humidity": float(data["humidity"]),
                "pressure": float(data["pressure"]),
            })

            log_event("Sensor data pushed to Master Pi")

        # Important:
        # Do not push room.get_status() to Master Pi continuously.
        # Status sync happens only on real events:
        # QR check-in, manual button, auto-fault, or Master remote-set.

        time.sleep(10)


# =============================================================================
# Flask routes
# =============================================================================
@app.route("/")
def dashboard():
    _refresh_today_bookings()

    return render_template(
        "room_dashboard.html",
        temperature=latest_data["temperature"],
        humidity=latest_data["humidity"],
        pressure=latest_data["pressure"],
        status=room.get_status(),
        prediction=ai_state["prediction"],
        anomaly=ai_state["anomaly"],
        daily_forecast=ai_state["daily_forecast"],
        qr_state=qr_state,
        today_bookings=today_bookings,
    )


@app.route("/api/data")
def api_data():
    _refresh_today_bookings()

    return jsonify({
        "temperature": latest_data["temperature"],
        "humidity": latest_data["humidity"],
        "pressure": latest_data["pressure"],
        "status": room.get_status(),
        "prediction": ai_state["prediction"],
        "anomaly": ai_state["anomaly"],
        "daily_forecast": ai_state["daily_forecast"],
        "today_bookings": today_bookings,
        "qr": {
            "scanner_running": qr_scanner.is_running(),
            "last_token": qr_state["last_token"],
            "last_result": qr_state["last_result"],
            "last_time": qr_state["last_time"],
        },
    })


@app.route("/set/<state>")
def set_state(state):
    state_map = {
        "available": "Available",
        "inuse": "In Use",
        "maintenance": "Maintenance",
        "fault": "Fault",
    }

    canonical = state_map.get(state.lower().replace("%20", ""))

    if not canonical:
        return jsonify({"error": "Invalid state"}), 400

    _apply_status(canonical)
    log_event(f"Manual status change → {canonical}")

    response = _send_status_to_master(canonical)

    return jsonify({
        "status": canonical,
        "master_response": response,
    })


@app.route("/remote-set", methods=["POST"])
def remote_set():
    try:
        data = request.get_json(force=True)
        new_status = data.get("new_status", "")
        valid_statuses = ["Available", "In Use", "Maintenance", "Fault"]

        if new_status not in valid_statuses:
            return jsonify({"error": f"Invalid status: {new_status}"}), 400

        _apply_status(new_status)
        log_event(f"Remote status set by Master Pi → {new_status}")

        return jsonify({
            "status": "ok",
            "new_status": new_status,
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/qr/validate/<token>")
def qr_validate(token):
    token = str(token).strip()

    if not token:
        return jsonify({
            "valid": False,
            "token": token,
            "message": "Empty token",
        })

    # If the token was already accepted by this Room Pi during this run,
    # keep the dashboard as accepted instead of showing invalid again.
    if token in accepted_tokens:
        _on_qr_success(token)
        return jsonify({
            "valid": True,
            "token": token,
            "message": "Token already accepted in this Room Pi session",
            "master_response": {"status": "success"},
        })

    response = send_message({
        "action": "validate_token",
        "room_id": ROOM_ID,
        "token": token,
    })

    valid = _master_response_is_success(response)

    if valid:
        log_event(f"QR validation accepted by Master Pi — response: {response}")
        _on_qr_success(token)
    else:
        log_event(f"QR validation rejected by Master Pi — response: {response}")
        _on_qr_failure(token)

    return jsonify({
        "valid": valid,
        "token": token,
        "master_response": response,
    })


# =============================================================================
# Entry point
# =============================================================================
if __name__ == "__main__":
    log_event(f"Room Pi starting — Room {ROOM_NAME} (ID {ROOM_ID})")

    _start_mqtt()
    threading.Thread(target=sensor_loop, daemon=True, name="SensorLoop").start()
    qr_scanner.start()

    import subprocess

    subprocess.run(
        ["fuser", "-k", f"{ROOM_PI_PORT}/tcp"],
        capture_output=True,
    )

    time.sleep(0.5)

    app.run(host="0.0.0.0", port=ROOM_PI_PORT, debug=False)

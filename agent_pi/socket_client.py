import json
import logging
import time
import uuid
import threading
import paho.mqtt.client as mqtt

logger = logging.getLogger(__name__)

BROKER        = "broker.hivemq.com"
PORT          = 1883
REQUEST_TOPIC = "piot/master/requests"
TIMEOUT       = 15


class SocketError(Exception):
    pass


def _send_request(action, data):
    reply_topic = f"piot/responses/agent_{uuid.uuid4().hex[:8]}"
    payload     = {**data, "action": action, "reply_topic": reply_topic}
    response    = {}
    got_reply   = threading.Event()

    def on_connect(client, userdata, flags, rc):
        if rc == 0:
            client.subscribe(reply_topic)

    def on_message(client, userdata, msg):
        try:
            response.update(json.loads(msg.payload.decode()))
            got_reply.set()
        except Exception as exc:
            logger.error("Response parse error: %s", exc)

    c = mqtt.Client(client_id=f"agent_{uuid.uuid4().hex[:6]}", clean_session=True)
    c.on_connect = on_connect
    c.on_message = on_message

    try:
        c.connect(BROKER, PORT, keepalive=30)
        c.loop_start()
        time.sleep(1.5)
        logger.info("[MQTT →] action=%s", action)
        c.publish(REQUEST_TOPIC, json.dumps(payload))
        if not got_reply.wait(timeout=TIMEOUT):
            raise SocketError(f"No response from Master Pi in {TIMEOUT}s")
        logger.info("[MQTT ←] status=%s", response.get("status"))
        return response
    except SocketError:
        raise
    except Exception as exc:
        raise SocketError(f"MQTT error: {exc}")
    finally:
        c.loop_stop()
        c.disconnect()


def register_user(full_name, email, password, student_staff_id):
    return _send_request("register", {"full_name": full_name, "email": email, "password": password, "student_staff_id": student_staff_id})

def login_user(email, password):
    return _send_request("login", {"email": email, "password": password})

def search_rooms(start_time, end_time):
    return _send_request("search_rooms", {"start_time": start_time, "end_time": end_time})

def book_room(user_id, room_id, start_time, end_time):
    return _send_request("book_room", {"user_id": user_id, "room_id": room_id, "start_time": start_time, "end_time": end_time})

def cancel_booking(booking_id, user_id):
    return _send_request("cancel_booking", {"booking_id": booking_id, "user_id": user_id})

def get_my_bookings(user_id):
    return _send_request("get_bookings", {"user_id": user_id})

def validate_token(room_id, token):
    return _send_request("validate_token", {"room_id": room_id, "token": token})

def checkout_room(room_id, user_id):
    return _send_request("checkout_room", {"room_id": room_id, "user_id": user_id})

def report_fault(room_id, user_id):
    return _send_request("report_fault", {"room_id": room_id, "user_id": user_id})


def get_room_info(room_id):
    return _send_request("get_room_info", {"room_id": room_id})


def update_room_status(room_id, new_status, user_id):
    return _send_request("update_room_status", {"room_id": room_id, "new_status": new_status, "user_id": user_id})

def join_waitlist(user_id, room_id, start_time, end_time):
    return _send_request("join_waitlist", {"user_id": user_id, "room_id": room_id, "start_time": start_time, "end_time": end_time})

def ping_master():
    try:
        _send_request("login", {"email": "ping@test.com", "password": "ping"})
        return True
    except SocketError:
        return False

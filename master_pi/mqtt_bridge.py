import paho.mqtt.client as mqtt
import json
import time
import requests
from database_utils import DatabaseUtils
from qr_generator import QRGenerator
from master_config import ROOM_PI_URLS, MQTT_BROKER, MQTT_PORT

REQUEST_TOPIC = "piot/master/requests"
RESPONSE_TOPIC = "piot/master/responses"

# Room Pi URLs are loaded from master_config.py.


def push_status_to_room_pi(room_id, new_status):
    """
    Push security/admin status changes from MQTT bridge to the physical Room Pi.
    Non-fatal: Master DB update remains successful even if Room Pi is offline.
    """
    url = ROOM_PI_URLS.get(room_id)

    if not url:
        print(f"[MQTT Bridge] No Room Pi URL registered for room {room_id}")
        return False

    try:
        response = requests.post(
            f"{url}/remote-set",
            json={"new_status": new_status},
            timeout=3
        )

        if response.status_code == 200:
            print(f"[MQTT Bridge] Pushed {new_status} to Room Pi {room_id} OK")
            return True

        print(f"[MQTT Bridge] Room Pi {room_id} returned {response.status_code}")
        return False

    except Exception as e:
        print(f"[MQTT Bridge] Could not reach Room Pi {room_id}: {e}")
        return False


def process_request(request):
    action = request.get('action')
    with DatabaseUtils() as db:
        if action == 'login':
            user = db.login_user(request['email'], request['password'])
            if user:
                db.add_log(user['user_id'], 'login', 'User logged in')
                return {"status": "success", "user_id": user['user_id'], "full_name": user['full_name'], "role": user['role']}
            return {"status": "error", "message": "Invalid credentials"}
        elif action == 'register':
            result = db.register_user(request['email'], request['password'], request['full_name'], request['student_staff_id'])
            if result:
                return {"status": "success", "message": "Registration successful"}
            return {"status": "error", "message": "Email or ID already exists"}
        elif action == 'search_rooms':
            rooms = db.search_available_rooms(request['start_time'], request['end_time'])
            for room in rooms:
                for key, value in room.items():
                    if hasattr(value, 'isoformat'):
                        room[key] = value.isoformat()
            return {"status": "success", "rooms": rooms}
        elif action == 'book_room':
            token = db.book_room(
                request['user_id'],
                request['room_id'],
                request['start_time'],
                request['end_time']
            )

            if token:
                qr_filename = None

                try:
                    cursor = db.connection.cursor(dictionary=True)
                    cursor.execute(
                        """
                        SELECT b.booking_id, b.token, r.room_name
                        FROM bookings b
                        JOIN rooms r ON b.room_id = r.room_id
                        WHERE b.token = %s
                        ORDER BY b.booking_id DESC
                        LIMIT 1
                        """,
                        (token,)
                    )
                    booking = cursor.fetchone()
                    cursor.close()

                    if booking:
                        qr = QRGenerator()
                        qr_filename, _ = qr.generate_token_qr(
                            booking['token'],
                            booking['booking_id'],
                            booking['room_name']
                        )

                except Exception as e:
                    print("[MQTT Bridge] QR generation error:", e)
                    qr_filename = None

                return {
                    "status": "success",
                    "token": token,
                    "qr_code": qr_filename,
                    "message": "Room booked successfully"
                }

            return {"status": "error", "message": "Booking failed"}
        elif action == 'cancel_booking':
            result = db.cancel_booking(request['booking_id'], request['user_id'])
            if result:
                return {"status": "success", "message": "Booking cancelled"}
            return {"status": "error", "message": "Cancel failed"}
        elif action == 'get_bookings':
            bookings = db.get_user_bookings(request['user_id'])
            for b in bookings:
                for key, value in b.items():
                    if hasattr(value, 'isoformat'):
                        b[key] = value.isoformat()
            return {"status": "success", "bookings": bookings}
        elif action == 'validate_token':
            booking = db.validate_token(request['room_id'], request['token'])
            if booking:
                db.update_room_status(request['room_id'], 'In Use')
                return {"status": "success", "message": "Token valid"}
            return {"status": "error", "message": "Invalid token"}
        elif action == 'report_fault':
            db.update_room_status(request['room_id'], 'Fault')
            return {"status": "success", "message": "Fault reported"}
        elif action == 'get_room_info':
            cursor = db.connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM rooms WHERE room_id = %s", (request['room_id'],))
            room = cursor.fetchone()
            if room:
                for key, value in room.items():
                    if hasattr(value, 'isoformat'):
                        room[key] = value.isoformat()
            cursor.close()
            return {"status": "success", "room": room}
        elif action == 'join_waitlist':
            position = db.join_waitlist(request['user_id'], request['room_id'], request['start_time'], request['end_time'])
            return {"status": "success", "position": position}
        elif action == 'checkout_room':
            db.update_room_status(request['room_id'], 'Available')
            return {"status": "success", "message": "Checked out"}
        elif action == 'update_room_status':
            resolved_room_id = db.resolve_room_id(request.get('room_id'))

            if resolved_room_id is None:
                return {
                    "status": "error",
                    "message": "Invalid room. Use A101 or the correct numeric room ID."
                }

            new_status = request.get('new_status')

            if not new_status:
                return {
                    "status": "error",
                    "message": "Missing new_status."
                }

            # 1. Update Master database
            db.update_room_status(resolved_room_id, new_status)

            db.add_log(
                None,
                'update_room_status',
                'Room ' + str(resolved_room_id) + ' changed to ' + new_status + ' by Agent Pi security'
            )

            # 2. Push same status to physical Room Pi dashboard
            room_pi_synced = push_status_to_room_pi(resolved_room_id, new_status)

            return {
                "status": "success",
                "message": "Room status updated to " + new_status,
                "room_pi_synced": room_pi_synced
            }
        elif action == 'update_environment':
            db.update_room_environment(request['room_id'], request['temperature'], request['humidity'], request['pressure'])
            return {"status": "success", "message": "Updated"}
        else:
            return {"status": "error", "message": "Unknown action"}

def on_message(client, userdata, msg):
    reply_topic = RESPONSE_TOPIC

    try:
        request = json.loads(msg.payload.decode())
        reply_topic = request.get('reply_topic', RESPONSE_TOPIC)

        print("[MQTT] Received:", request.get('action'), "-> replying to", reply_topic)

        response = process_request(request)

    except Exception as e:
        print("[MQTT] Error:", e)
        response = {
            "status": "error",
            "message": str(e)
        }

    try:
        client.publish(reply_topic, json.dumps(response))
        print("[MQTT] Sent response:", response.get('status'))
    except Exception as e:
        print("[MQTT] Failed to send response:", e)

client = mqtt.Client(client_id="master_pi_bridge")
client.on_message = on_message
client.connect(MQTT_BROKER, MQTT_PORT, 60)
client.subscribe(REQUEST_TOPIC)
print("[MQTT Bridge] Listening on", REQUEST_TOPIC)
client.loop_forever()

# =============================================================================
# socket_server.py - Master Pi Socket Server
# =============================================================================
# Handles all TCP socket requests from Agent Pi and Room Pi.
# Uses threading to handle multiple client connections simultaneously.
# =============================================================================

import socket
import json
import threading
import logging
from database_utils import DatabaseUtils
from qr_generator import QRGenerator
from mqtt_publisher import MQTTPublisher
from master_config import ROOM_PI_URLS, SOCKET_HOST, SOCKET_PORT
try:
    import requests as _requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

# Room Pi URLs are loaded from master_config.py.
# This avoids chasing IP addresses across multiple files before the demo.


def _push_to_room_pi(room_id, new_status):
    if not REQUESTS_AVAILABLE:
        return
    try:
        rid = int(str(room_id)) if str(room_id).isdigit() else room_id
    except Exception:
        rid = room_id
    url = ROOM_PI_URLS.get(rid)
    if not url:
        return
    try:
        r = _requests.post(f"{url}/remote-set",
                           json={"new_status": new_status}, timeout=3)
        logger.info(f"HTTP push {new_status} to Room Pi {rid} — {r.status_code}")
    except Exception as e:
        logger.warning(f"Could not push to Room Pi {rid}: {e}")


def _mqtt_fire(method_name, *args):
    try:
        pub = MQTTPublisher()
        if pub.connect():
            getattr(pub, method_name)(*args)
            pub.disconnect()
    except Exception as e:
        logger.error(f"MQTT {method_name} error: {e}")

logging.basicConfig(
    level=logging.DEBUG,
    format='[%(asctime)s] %(levelname)s: %(message)s',
    handlers=[
        logging.FileHandler('master_pi.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Prevent concurrent MySQL access from multiple Room/Agent Pi socket threads.
DB_REQUEST_LOCK = threading.Lock()


class MasterSocketServer:
    """Socket server on Master Pi to handle requests from Agent and Room Pis."""

    def __init__(self, host='0.0.0.0', port=65432):
        self.host = host
        self.port = port
        self.server_socket = None

    def start(self):
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)
        logger.info("Socket server listening on " + self.host + ":" + str(self.port))
        while True:
            client_socket, address = self.server_socket.accept()
            logger.info("Connection from " + str(address))
            thread = threading.Thread(target=self.handle_client, args=(client_socket, address))
            thread.daemon = True
            thread.start()

    def handle_client(self, client_socket, address):
        try:
            data = client_socket.recv(4096).decode('utf-8')
            if not data:
                return
            request = json.loads(data)
            logger.info("Raw request from " + str(address) + ": " + str(request))
            logger.info("Received: " + str(request.get('action', 'unknown')) + " from " + str(address))
            # Serialize database-facing request handling to avoid MySQL connector crashes
            # when Room Pi sends status/environment/anomaly requests very close together.
            with DB_REQUEST_LOCK:
                response = self.process_request(request)
            client_socket.sendall(json.dumps(response).encode('utf-8'))
            logger.info("Sent response: " + response['status'])
        except json.JSONDecodeError:
            error_response = {"status": "error", "message": "Invalid JSON format"}
            client_socket.sendall(json.dumps(error_response).encode('utf-8'))
        except Exception as e:
            logger.error("Error handling client: " + str(e))
            error_response = {"status": "error", "message": str(e)}
            client_socket.sendall(json.dumps(error_response).encode('utf-8'))
        finally:
            client_socket.close()

    def process_request(self, request):
        if request.get('action') == 'unknown' and isinstance(request.get('message'), str):
            try:
                nested_request = json.loads(request.get('message'))
                if isinstance(nested_request, dict) and nested_request.get('action'):
                    logger.info("Unwrapped nested Room Pi request: " + str(nested_request))
                    request = nested_request
            except Exception as e:
                logger.warning("Failed to unwrap nested Room Pi request: " + str(e))

        action = request.get('action')
        with DatabaseUtils() as db:
            if action == 'register':
                return self.handle_register(db, request)
            elif action == 'login':
                return self.handle_login(db, request)
            elif action == 'search_rooms':
                return self.handle_search_rooms(db, request)
            elif action == 'book_room':
                return self.handle_book_room(db, request)
            elif action == 'cancel_booking':
                return self.handle_cancel_booking(db, request)
            elif action == 'validate_token':
                return self.handle_validate_token(db, request)
            elif action == 'get_bookings':
                return self.handle_get_bookings(db, request)
            elif action == 'report_fault':
                return self.handle_report_fault(db, request)
            elif action == 'update_room_status':
                return self.handle_update_room_status(db, request)
            elif action == 'get_room_info':
                return self.handle_get_room_info(db, request)
            elif action == 'update_environment':
                return self.handle_update_environment(db, request)
            elif action == 'log_anomaly':
                return self.handle_log_anomaly(db, request)
            elif action == 'checkout_room':
                return self.handle_checkout_room(db, request)
            elif action == 'join_waitlist':
                return self.handle_join_waitlist(db, request)
            else:
                return {"status": "error", "message": "Unknown action: " + str(action)}

    def handle_register(self, db, request):
        result = db.register_user(
            request['email'], request['password'],
            request['full_name'], request['student_staff_id']
        )
        if result:
            db.add_log(None, 'register', 'New user registered: ' + request['email'])
            return {"status": "success", "message": "Registration successful"}
        return {"status": "error", "message": "Email or ID already exists"}

    def handle_login(self, db, request):
        user = db.login_user(request['email'], request['password'])
        if user:
            db.add_log(user['user_id'], 'login', 'User logged in: ' + user['full_name'])
            return {
                "status": "success",
                "user_id": user['user_id'],
                "full_name": user['full_name'],
                "role": user['role']
            }
        return {"status": "error", "message": "Invalid credentials"}

    def handle_search_rooms(self, db, request):
        rooms = db.search_available_rooms(request['start_time'], request['end_time'])
        for room in rooms:
            for key, value in room.items():
                if hasattr(value, 'isoformat'):
                    room[key] = value.isoformat()
        return {"status": "success", "rooms": rooms}

    def handle_book_room(self, db, request):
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
                    SELECT b.booking_id, r.room_name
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
                    qr_gen = QRGenerator()
                    qr_filename, qr_path = qr_gen.generate_token_qr(
                        token,
                        booking['booking_id'],
                        booking['room_name']
                    )

            except Exception as e:
                logger.error("QR generation error: " + str(e))
                qr_filename = None

            db.add_log(
                request['user_id'],
                'book_room',
                'Booked room ' + str(request['room_id'])
            )

            return {
                "status": "success",
                "token": token,
                "qr_code": qr_filename,
                "message": "Room booked successfully"
            }

        return {"status": "error", "message": "Booking failed"}

    def handle_cancel_booking(self, db, request):
        """Cancel a booking. If someone is on the waitlist, auto-assign the slot
        to the next person and notify them via MQTT (Smart Waitlist Enhancement)."""
        # Get booking details before cancelling
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM bookings WHERE booking_id = %s", (request['booking_id'],))
        booking = cursor.fetchone()
        cursor.close()

        result = db.cancel_booking(request['booking_id'], request['user_id'])
        if result and booking:
            db.add_log(request['user_id'], 'cancel_booking', 'Cancelled booking ' + str(request['booking_id']))

            # Check waitlist for this room and time slot
            next_in_line = db.get_next_in_waitlist(booking['room_id'], booking['start_time'])
            if next_in_line:
                # Auto-assign the slot to the next person in the waitlist
                new_token = db.book_room(
                    next_in_line['user_id'], booking['room_id'],
                    str(booking['start_time']), str(booking['end_time'])
                )
                if new_token:
                    # Mark waitlist entry as offered
                    db.promote_waitlist(next_in_line['waitlist_id'])
                    db.add_log(next_in_line['user_id'], 'waitlist_promoted',
                               'Auto-assigned room ' + str(booking['room_id']) + ' from waitlist')

                    # Notify the student via MQTT broadcast
                    try:
                        publisher = MQTTPublisher()
                        if publisher.connect():
                            publisher.broadcast_alert(
                                'Waitlist update: A slot opened for room ' + str(booking['room_id']) +
                                '. User ' + next_in_line['full_name'] + ' has been auto-assigned.')
                            publisher.disconnect()
                    except Exception as e:
                        logger.error("MQTT waitlist notification error: " + str(e))

                    logger.info("Waitlist: Auto-assigned room to user " + str(next_in_line['user_id']))

            return {"status": "success", "message": "Booking cancelled"}
        return {"status": "error", "message": "Cancel failed"}

    def handle_validate_token(self, db, request):
        room_id = request['room_id']
        booking = db.validate_token(room_id, request['token'])
        if booking:
            db.update_room_status(room_id, 'In Use')
            db.add_log(booking['user_id'], 'checkin',
                       'Checked into room ' + str(room_id))
            # Push In Use to Room Pi immediately
            _push_to_room_pi(room_id, 'In Use')
            try:
                cur = db.connection.cursor(dictionary=True)
                cur.execute("SELECT room_name FROM rooms WHERE room_id = %s", (room_id,))
                row = cur.fetchone(); cur.close()
                room_name = row['room_name'] if row else str(room_id)
            except Exception:
                room_name = str(room_id)
            _mqtt_fire('broadcast_room_status', room_name, 'In Use')
            return {"status": "success", "message": "Token valid, access granted"}
        return {"status": "error", "message": "Invalid or used token"}

    def handle_checkout_room(self, db, request):
        room_id = request['room_id']
        db.update_room_status(room_id, 'Available')
        db.add_log(request['user_id'], 'checkout',
                   'Checked out of room ' + str(room_id))
        _push_to_room_pi(room_id, 'Available')
        try:
            cur = db.connection.cursor(dictionary=True)
            cur.execute("SELECT room_name FROM rooms WHERE room_id = %s", (room_id,))
            row = cur.fetchone(); cur.close()
            room_name = row['room_name'] if row else str(room_id)
        except Exception:
            room_name = str(room_id)
        _mqtt_fire('broadcast_room_status', room_name, 'Available')
        return {"status": "success", "message": "Room checked out, status set to Available"}

    def handle_get_bookings(self, db, request):
        bookings = db.get_user_bookings(request['user_id'])
        for b in bookings:
            for key, value in b.items():
                if hasattr(value, 'isoformat'):
                    b[key] = value.isoformat()
        return {"status": "success", "bookings": bookings}

    def handle_report_fault(self, db, request):
        room_id = request['room_id']
        db.update_room_status(room_id, 'Fault')
        db.add_log(request.get('user_id'), 'report_fault',
                   'Room ' + str(room_id) + ' reported as Fault')
        logger.warning("FAULT reported for room " + str(room_id))
        # Get room name for MQTT
        try:
            cur = db.connection.cursor(dictionary=True)
            cur.execute("SELECT room_name FROM rooms WHERE room_id = %s", (room_id,))
            row = cur.fetchone(); cur.close()
            room_name = row['room_name'] if row else str(room_id)
        except Exception:
            room_name = str(room_id)
        # Notify security via MQTT + push to Room Pi dashboard
        _mqtt_fire('notify_fault', room_name, room_id)
        _push_to_room_pi(room_id, 'Fault')
        return {"status": "success", "message": "Fault reported to admin and security notified"}

    def handle_update_room_status(self, db, request):
        resolved_room_id = db.resolve_room_id(request.get('room_id'))

        if resolved_room_id is None:
            return {
                "status": "error",
                "message": "Invalid room. Use A101 or the correct numeric room ID."
            }

        new_status = request.get('new_status')

        # Master override rule:
        # If the room is already under Maintenance, automatic Room Pi Fault updates
        # must not overwrite it. Maintenance is an admin-level state.
        try:
            cursor = db.connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT status FROM rooms WHERE room_id = %s",
                (resolved_room_id,)
            )
            current_room = cursor.fetchone()
            cursor.close()

            current_status = current_room['status'] if current_room else None
            sender_user_id = request.get('user_id')

            if current_status == 'Maintenance' and new_status == 'Fault' and sender_user_id in (0, '0', '', None):
                db.add_log(
                    None,
                    'ignored_auto_fault',
                    'Ignored automatic Fault for room ' + str(resolved_room_id) + ' because room is under Maintenance'
                )
                return {
                    "status": "success",
                    "message": "Automatic Fault ignored because room is under Maintenance"
                }

        except Exception as e:
            logger.warning("Maintenance override check failed: " + str(e))

        db.update_room_status(resolved_room_id, new_status)

        user_id = request.get('user_id')
        if user_id in (0, '0', '', None):
            user_id = None

        db.add_log(
            user_id,
            'update_room_status',
            'Room ' + str(resolved_room_id) + ' changed to ' + new_status
        )

        # MQTT publishing is intentionally not triggered inside socket status updates.
        # This prevents repeated MQTT reconnects and Raspberry Pi socket crashes.
        # Room status is persisted in the database and can be read by Master, Agent, and Room Pi.

        return {
            "status": "success",
            "message": "Room status updated to " + new_status
        }

    def handle_get_room_info(self, db, request):
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM rooms WHERE room_id = %s", (request['room_id'],))
        room = cursor.fetchone()
        if room:
            for key, value in room.items():
                if hasattr(value, 'isoformat'):
                    room[key] = value.isoformat()
        cursor.close()
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT b.*, u.full_name FROM bookings b
            JOIN users u ON b.user_id = u.user_id
            WHERE b.room_id = %s AND b.status = 'active'
            AND DATE(b.start_time) = CURDATE()
            ORDER BY b.start_time
        """, (request['room_id'],))
        bookings = cursor.fetchall()
        for b in bookings:
            for key, value in b.items():
                if hasattr(value, 'isoformat'):
                    b[key] = value.isoformat()
        cursor.close()
        return {"status": "success", "room": room, "today_bookings": bookings}

    def handle_update_environment(self, db, request):
        db.update_room_environment(
            request['room_id'],
            request['temperature'], request['humidity'], request['pressure']
        )
        return {"status": "success", "message": "Environment data updated"}

    def handle_log_anomaly(self, db, request):
        room_id = request.get('room_id')
        message = request.get('message', 'Room anomaly detected')

        db.add_log(
            None,
            'log_anomaly',
            'Room ' + str(room_id) + ': ' + str(message)
        )

        return {
            "status": "success",
            "message": "Anomaly logged successfully"
        }

    def handle_join_waitlist(self, db, request):
        """Handle waitlist join request from Agent Pi.
        Adds the student to the queue for a fully booked room."""
        position = db.join_waitlist(
            request['user_id'], request['room_id'],
            request['start_time'], request['end_time']
        )
        db.add_log(request['user_id'], 'join_waitlist',
                   'Joined waitlist for room ' + str(request['room_id']) + ' at position ' + str(position))
        return {"status": "success", "position": position,
                "message": "Added to waitlist at position " + str(position)}


if __name__ == '__main__':
    server = MasterSocketServer(host=SOCKET_HOST, port=SOCKET_PORT)
    server.start()

import mysql.connector
from datetime import datetime
import hashlib
import secrets
from master_config import DB_HOST, DB_USER, DB_PASSWORD, DB_NAME


class DatabaseUtils:
    _instance = None

    def __new__(cls, connection=None):
        if connection is not None:
            instance = super().__new__(cls)
            return instance
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    HOST = DB_HOST
    USER = DB_USER
    PASSWORD = DB_PASSWORD
    DATABASE = DB_NAME

    def __init__(self, connection=None):
        if connection is None:
            connection = mysql.connector.connect(
                host=DatabaseUtils.HOST,
                user=DatabaseUtils.USER,
                password=DatabaseUtils.PASSWORD,
                database=DatabaseUtils.DATABASE
            )
        self.connection = connection

    def close(self):
        self.connection.close()
        DatabaseUtils._instance = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def create_tables(self):
        cursor = self.connection.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INT NOT NULL AUTO_INCREMENT,
                email VARCHAR(255) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                full_name VARCHAR(255) NOT NULL,
                student_staff_id VARCHAR(50) NOT NULL UNIQUE,
                role ENUM('user', 'admin', 'security') NOT NULL DEFAULT 'user',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id)
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS rooms (
                room_id INT NOT NULL AUTO_INCREMENT,
                room_name VARCHAR(50) NOT NULL UNIQUE,
                status ENUM('Available', 'In Use', 'Maintenance', 'Fault') DEFAULT 'Available',
                temperature FLOAT DEFAULT 0.0,
                humidity FLOAT DEFAULT 0.0,
                pressure FLOAT DEFAULT 0.0,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                PRIMARY KEY (room_id)
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                booking_id INT NOT NULL AUTO_INCREMENT,
                user_id INT NOT NULL,
                room_id INT NOT NULL,
                start_time DATETIME NOT NULL,
                end_time DATETIME NOT NULL,
                token VARCHAR(64),
                token_used BOOLEAN DEFAULT FALSE,
                status ENUM('active', 'cancelled', 'completed') DEFAULT 'active',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (booking_id),
                FOREIGN KEY (user_id) REFERENCES users(user_id),
                FOREIGN KEY (room_id) REFERENCES rooms(room_id)
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS logs (
                log_id INT NOT NULL AUTO_INCREMENT,
                user_id INT,
                action VARCHAR(100) NOT NULL,
                details TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (log_id),
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)
        self.connection.commit()
        cursor.close()
        print("All tables created successfully.")

    def hash_password(self, password):
        return hashlib.sha256(password.encode()).hexdigest()

    def register_user(self, email, password, full_name, student_staff_id, role='user'):
        cursor = self.connection.cursor()
        password_hash = self.hash_password(password)
        try:
            cursor.execute(
                "INSERT INTO users (email, password_hash, full_name, student_staff_id, role) VALUES (%s, %s, %s, %s, %s)",
                (email, password_hash, full_name, student_staff_id, role)
            )
            self.connection.commit()
            return True
        except mysql.connector.IntegrityError:
            return False
        finally:
            cursor.close()

    def login_user(self, email, password):
        cursor = self.connection.cursor(dictionary=True)
        password_hash = self.hash_password(password)
        cursor.execute(
            "SELECT * FROM users WHERE email = %s AND password_hash = %s",
            (email, password_hash)
        )
        user = cursor.fetchone()
        cursor.close()
        return user

    def get_all_users(self):
        cursor = self.connection.cursor(dictionary=True)
        cursor.execute("SELECT user_id, email, full_name, student_staff_id, role, created_at FROM users")
        users = cursor.fetchall()
        cursor.close()
        return users

    def delete_user(self, user_id):
        cursor = self.connection.cursor()
        cursor.execute("DELETE FROM logs WHERE user_id = %s", (user_id,))
        cursor.execute("DELETE FROM bookings WHERE user_id = %s", (user_id,))
        cursor.execute("DELETE FROM users WHERE user_id = %s", (user_id,))
        self.connection.commit()
        affected = cursor.rowcount
        cursor.close()
        return affected == 1

    def get_all_rooms(self):
        cursor = self.connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM rooms")
        rooms = cursor.fetchall()
        cursor.close()
        return rooms
    
    def resolve_room_id(self, room_identifier):
        """
        Convert either a numeric room_id or a room_name like A101
        into the real numeric room_id used by the database.
        """
        cursor = self.connection.cursor(dictionary=True)

        try:
            room_text = str(room_identifier).strip()

            if room_text.isdigit():
                cursor.execute(
                    "SELECT room_id FROM rooms WHERE room_id = %s",
                    (int(room_text),)
                )
            else:
                cursor.execute(
                    "SELECT room_id FROM rooms WHERE UPPER(room_name) = UPPER(%s)",
                    (room_text,)
                )

            room = cursor.fetchone()

            if room is None:
                return None

            return room["room_id"]

        finally:
            cursor.close()

    def update_room_status(self, room_id, status):
        cursor = self.connection.cursor()
        cursor.execute("UPDATE rooms SET status = %s WHERE room_id = %s", (status, room_id))
        self.connection.commit()
        cursor.close()

    def update_room_environment(self, room_id, temperature, humidity, pressure):
        cursor = self.connection.cursor()
        cursor.execute(
            "UPDATE rooms SET temperature = %s, humidity = %s, pressure = %s WHERE room_id = %s",
            (temperature, humidity, pressure, room_id)
        )
        self.connection.commit()
        cursor.close()

    def search_available_rooms(self, start_time, end_time):
        cursor = self.connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT r.* FROM rooms r
            WHERE r.status = 'Available'
            AND r.room_id NOT IN (
                SELECT b.room_id FROM bookings b
                WHERE b.status = 'active'
                AND b.start_time < %s AND b.end_time > %s
            )
        """, (end_time, start_time))
        rooms = cursor.fetchall()
        cursor.close()
        return rooms

    def book_room(self, user_id, room_id, start_time, end_time):
        cursor = self.connection.cursor()
        token = secrets.token_hex(16)
        try:
            cursor.execute(
                "INSERT INTO bookings (user_id, room_id, start_time, end_time, token) VALUES (%s, %s, %s, %s, %s)",
                (user_id, room_id, start_time, end_time, token)
            )
            self.connection.commit()
            return token
        except Exception as e:
            print("Booking error: " + str(e))
            return None
        finally:
            cursor.close()

    def cancel_booking(self, booking_id, user_id):
        cursor = self.connection.cursor()
        cursor.execute(
            "UPDATE bookings SET status = 'cancelled' WHERE booking_id = %s AND user_id = %s AND status = 'active'",
            (booking_id, user_id)
        )
        self.connection.commit()
        affected = cursor.rowcount
        cursor.close()
        return affected == 1

    def validate_token(self, room_id, token):
        cursor = self.connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM bookings WHERE room_id = %s AND token = %s AND token_used = FALSE AND status = 'active'",
            (room_id, token)
        )
        booking = cursor.fetchone()
        if booking:
            cursor.execute("UPDATE bookings SET token_used = TRUE WHERE booking_id = %s", (booking['booking_id'],))
            self.connection.commit()
        cursor.close()
        return booking

    def get_user_bookings(self, user_id):
        cursor = self.connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT b.*, r.room_name FROM bookings b
            JOIN rooms r ON b.room_id = r.room_id
            WHERE b.user_id = %s ORDER BY b.start_time DESC
        """, (user_id,))
        bookings = cursor.fetchall()
        cursor.close()
        return bookings

    def get_all_bookings(self):
        cursor = self.connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT b.*, r.room_name, u.full_name FROM bookings b
            JOIN rooms r ON b.room_id = r.room_id
            JOIN users u ON b.user_id = u.user_id
            ORDER BY b.start_time DESC
        """)
        bookings = cursor.fetchall()
        cursor.close()
        return bookings

    def add_log(self, user_id, action, details=""):
        cursor = self.connection.cursor()
        cursor.execute(
            "INSERT INTO logs (user_id, action, details) VALUES (%s, %s, %s)",
            (user_id, action, details)
        )
        self.connection.commit()
        cursor.close()

    def get_all_logs(self):
        cursor = self.connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT l.*, u.full_name FROM logs l
            LEFT JOIN users u ON l.user_id = u.user_id
            ORDER BY l.timestamp DESC
        """)
        logs = cursor.fetchall()
        cursor.close()
        return logs

    # ---- Waitlist Operations (Custom Enhancement: Smart Waitlist) ----

    def join_waitlist(self, user_id, room_id, start_time, end_time):
        """Add a student to the waitlist queue for a fully booked room.
        Position is calculated based on existing waitlist entries."""
        cursor = self.connection.cursor()
        # Calculate the next position in the queue
        cursor.execute(
            "SELECT COUNT(*) FROM waitlist WHERE room_id = %s AND start_time = %s AND status = 'waiting'",
            (room_id, start_time)
        )
        count = cursor.fetchone()[0]
        position = count + 1
        cursor.execute(
            "INSERT INTO waitlist (user_id, room_id, start_time, end_time, position) VALUES (%s, %s, %s, %s, %s)",
            (user_id, room_id, start_time, end_time, position)
        )
        self.connection.commit()
        cursor.close()
        return position

    def get_next_in_waitlist(self, room_id, start_time):
        """Get the next person in the waitlist queue for a specific room and time.
        Returns the student with the lowest position number."""
        cursor = self.connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM waitlist WHERE room_id = %s AND start_time = %s AND status = 'waiting' ORDER BY position ASC LIMIT 1",
            (room_id, start_time)
        )
        entry = cursor.fetchone()
        cursor.close()
        return entry

    def promote_waitlist(self, waitlist_id):
        """Mark a waitlist entry as offered (slot became available)."""
        cursor = self.connection.cursor()
        cursor.execute(
            "UPDATE waitlist SET status = 'offered' WHERE waitlist_id = %s",
            (waitlist_id,)
        )
        self.connection.commit()
        cursor.close()

    def get_waitlist_for_room(self, room_id):
        """Get all waiting entries for a specific room."""
        cursor = self.connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT w.*, u.full_name, r.room_name FROM waitlist w
            JOIN users u ON w.user_id = u.user_id
            JOIN rooms r ON w.room_id = r.room_id
            WHERE w.room_id = %s AND w.status = 'waiting'
            ORDER BY w.position ASC
        """, (room_id,))
        entries = cursor.fetchall()
        cursor.close()
        return entries

    def get_all_waitlist(self):
        """Get all waitlist entries for admin view."""
        cursor = self.connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT w.*, u.full_name, r.room_name FROM waitlist w
            JOIN users u ON w.user_id = u.user_id
            JOIN rooms r ON w.room_id = r.room_id
            ORDER BY w.created_at DESC
        """)
        entries = cursor.fetchall()
        cursor.close()
        return entries

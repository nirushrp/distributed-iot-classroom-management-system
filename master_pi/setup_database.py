from database_utils import DatabaseUtils


def setup():
    with DatabaseUtils() as db:
        # Create all tables
        db.create_tables()

        # Add admin account (predefined)
        db.register_user("admin@rmit.edu.au", "Admin@123", "System Admin", "ADMIN001", "admin")

        # Add sample users
        db.register_user("nirush@rmit.edu.au", "User@123", "Nirush Jai", "s4152208", "user")
        db.register_user("kings@rmit.edu.au", "User@123", "Kingston Arockiasamy", "s4156256", "user")
        db.register_user("vishnu@rmit.edu.au", "User@123", "Vishnu Dev", "s4150000", "user")

        # Add security staff
        db.register_user("security1@rmit.edu.au", "Staff@123", "Guard One", "SEC001", "security")
        db.register_user("security2@rmit.edu.au", "Staff@123", "Guard Two", "SEC002", "security")

        # Add sample rooms
        cursor = db.connection.cursor()
        rooms = [
            ("A101", "Available", 22.5, 45.0, 1013.0),
            ("A102", "Available", 23.0, 50.0, 1012.5),
            ("A203", "Available", 21.8, 48.0, 1013.2),
            ("A204", "Available", 24.0, 42.0, 1012.8),
            ("B101", "Available", 22.0, 46.0, 1013.1),
        ]
        for room in rooms:
            try:
                cursor.execute(
                    "INSERT INTO rooms (room_name, status, temperature, humidity, pressure) VALUES (%s, %s, %s, %s, %s)",
                    room
                )
            except Exception:
                pass
        db.connection.commit()
        cursor.close()

        # Add sample log
        db.add_log(1, "system_init", "Database initialized with sample data")

        print("Database setup complete!")
        print(f"Users: {len(db.get_all_users())}")
        print(f"Rooms: {len(db.get_all_rooms())}")


if __name__ == "__main__":
    setup()

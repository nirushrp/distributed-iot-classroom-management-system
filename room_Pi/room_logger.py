from datetime import datetime


def log_event(message):
    with open("room_log.txt", "a") as file:
        file.write(f"{datetime.now()} - {message}\n")

import paho.mqtt.client as mqtt
import json
import logging
import time
from master_config import MQTT_BROKER, MQTT_PORT

logging.basicConfig(level=logging.DEBUG, format='[%(asctime)s] %(levelname)s: %(message)s',
    handlers=[logging.FileHandler('master_pi.log'), logging.StreamHandler()])
logger = logging.getLogger(__name__)


class MQTTPublisher:
    TOPIC_ALERTS = "piot/classroom/alerts"
    TOPIC_SECURITY = "piot/classroom/security"
    TOPIC_ROOM_STATUS = "piot/classroom/room_status"
    TOPIC_ADMIN = "piot/classroom/admin"

    def __init__(self, broker=MQTT_BROKER, port=MQTT_PORT):
        self.broker = broker
        self.port = port
        try:
            self.client = mqtt.Client(
                mqtt.CallbackAPIVersion.VERSION1,
                client_id="master_pi_publisher"
            )
        except AttributeError:
            self.client = mqtt.Client(client_id="master_pi_publisher")
        self.client.on_connect = self.on_connect
        self.client.on_disconnect = self.on_disconnect
        self.connected = False

    def on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            logger.info("Connected to MQTT broker")
            self.connected = True
        else:
            logger.error("Failed to connect, code: " + str(rc))

    def on_disconnect(self, client, userdata, rc):
        logger.warning("Disconnected from MQTT broker")
        self.connected = False

    def connect(self):
        try:
            self.client.connect(self.broker, self.port, 60)
            self.client.loop_start()
            time.sleep(2)
            return self.connected
        except Exception as e:
            logger.error("MQTT connection error: " + str(e))
            return False

    def disconnect(self):
        self.client.loop_stop()
        self.client.disconnect()

    def publish(self, topic, message):
        payload = json.dumps(message)
        result = self.client.publish(topic, payload)
        if result.rc == 0:
            logger.info("Published to " + topic)
        else:
            logger.error("Failed to publish to " + topic)
        return result.rc == 0

    def broadcast_alert(self, message_text):
        message = {"type": "alert", "message": message_text, "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")}
        return self.publish(self.TOPIC_ALERTS, message)

    def notify_fault(self, room_name, room_id):
        message = {"type": "fault", "room_name": room_name, "room_id": room_id, "message": "FAULT: Room " + room_name + " requires inspection", "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")}
        self.publish(self.TOPIC_SECURITY, message)
        self.publish(self.TOPIC_ALERTS, message)
        return True

    def announce_maintenance(self, room_name):
        message = {"type": "maintenance", "room_name": room_name, "message": "Room " + room_name + " down, waiting for maintenance", "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")}
        return self.publish(self.TOPIC_ALERTS, message)

    def broadcast_room_status(self, room_name, new_status):
        message = {"type": "room_status_change", "room_name": room_name, "new_status": new_status, "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")}
        return self.publish(self.TOPIC_ROOM_STATUS, message)

    def broadcast_admin_command(self, command_text):
        message = {"type": "admin_command", "message": command_text, "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")}
        return self.publish(self.TOPIC_ADMIN, message)


if __name__ == "__main__":
    publisher = MQTTPublisher()
    if publisher.connect():
        print("MQTT Publisher connected!")
        publisher.broadcast_alert("System online - Master Pi active")
        time.sleep(1)
        publisher.notify_fault("A204", 4)
        time.sleep(1)
        publisher.announce_maintenance("A204")
        time.sleep(1)
        publisher.disconnect()
        print("All test messages published!")
    else:
        print("Failed to connect to MQTT broker")

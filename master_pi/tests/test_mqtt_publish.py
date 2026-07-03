"""
MQTT publish message format tests for Nirush's Master Pi component.

These tests verify:
- MQTT topic constants
- alert payload format
- fault/security payload format
- maintenance payload format
- room status payload format
- admin command payload format

The tests do not connect to the real MQTT broker.
They replace publish() with a fake recorder so only message structure is tested.

Run from master_pi folder:
    python3 -m pytest tests/test_mqtt_publish.py -v
"""

from mqtt_publisher import MQTTPublisher


class FakeMQTTPublisher(MQTTPublisher):
    """Fake publisher that records messages instead of sending to MQTT broker."""

    def __init__(self):
        super().__init__(broker="test-broker", port=1883)
        self.published_messages = []

    def publish(self, topic, message):
        self.published_messages.append({
            "topic": topic,
            "message": message,
        })
        return True


def test_mqtt_topic_constants_are_correct():
    publisher = FakeMQTTPublisher()

    assert publisher.TOPIC_ALERTS == "piot/classroom/alerts"
    assert publisher.TOPIC_SECURITY == "piot/classroom/security"
    assert publisher.TOPIC_ROOM_STATUS == "piot/classroom/room_status"
    assert publisher.TOPIC_ADMIN == "piot/classroom/admin"


def test_broadcast_alert_message_format():
    publisher = FakeMQTTPublisher()

    result = publisher.broadcast_alert("System online")

    assert result is True
    assert len(publisher.published_messages) == 1

    published = publisher.published_messages[0]

    assert published["topic"] == publisher.TOPIC_ALERTS
    assert published["message"]["type"] == "alert"
    assert published["message"]["message"] == "System online"
    assert "timestamp" in published["message"]


def test_notify_fault_publishes_to_security_and_alert_topics():
    publisher = FakeMQTTPublisher()

    result = publisher.notify_fault("A101", 1)

    assert result is True
    assert len(publisher.published_messages) == 2

    topics = [item["topic"] for item in publisher.published_messages]

    assert publisher.TOPIC_SECURITY in topics
    assert publisher.TOPIC_ALERTS in topics

    for published in publisher.published_messages:
        message = published["message"]

        assert message["type"] == "fault"
        assert message["room_name"] == "A101"
        assert message["room_id"] == 1
        assert "FAULT: Room A101 requires inspection" == message["message"]
        assert "timestamp" in message


def test_announce_maintenance_message_format():
    publisher = FakeMQTTPublisher()

    result = publisher.announce_maintenance("A101")

    assert result is True
    assert len(publisher.published_messages) == 1

    published = publisher.published_messages[0]
    message = published["message"]

    assert published["topic"] == publisher.TOPIC_ALERTS
    assert message["type"] == "maintenance"
    assert message["room_name"] == "A101"
    assert message["message"] == "Room A101 down, waiting for maintenance"
    assert "timestamp" in message


def test_broadcast_room_status_message_format():
    publisher = FakeMQTTPublisher()

    result = publisher.broadcast_room_status("A101", "Fault")

    assert result is True
    assert len(publisher.published_messages) == 1

    published = publisher.published_messages[0]
    message = published["message"]

    assert published["topic"] == publisher.TOPIC_ROOM_STATUS
    assert message["type"] == "room_status_change"
    assert message["room_name"] == "A101"
    assert message["new_status"] == "Fault"
    assert "timestamp" in message


def test_broadcast_admin_command_message_format():
    publisher = FakeMQTTPublisher()

    result = publisher.broadcast_admin_command("Refresh dashboards")

    assert result is True
    assert len(publisher.published_messages) == 1

    published = publisher.published_messages[0]
    message = published["message"]

    assert published["topic"] == publisher.TOPIC_ADMIN
    assert message["type"] == "admin_command"
    assert message["message"] == "Refresh dashboards"
    assert "timestamp" in message

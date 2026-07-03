from abc import ABC, abstractmethod


class RoomState(ABC):
    """Abstract base class for room states (State Pattern - NEW, not taught in lectures)."""

    @abstractmethod
    def get_status(self):
        pass

    @abstractmethod
    def get_color(self):
        pass

    @abstractmethod
    def can_book(self):
        pass

    @abstractmethod
    def can_checkin(self):
        pass

    @abstractmethod
    def allowed_transitions(self):
        pass


class AvailableState(RoomState):
    def get_status(self):
        return "Available"

    def get_color(self):
        return "#44aa44"

    def can_book(self):
        return True

    def can_checkin(self):
        return True

    def allowed_transitions(self):
        return ["In Use", "Maintenance", "Fault"]


class InUseState(RoomState):
    def get_status(self):
        return "In Use"

    def get_color(self):
        return "#ffaa00"

    def can_book(self):
        return False

    def can_checkin(self):
        return False

    def allowed_transitions(self):
        return ["Available", "Fault"]


class MaintenanceState(RoomState):
    def get_status(self):
        return "Maintenance"

    def get_color(self):
        return "#ff8800"

    def can_book(self):
        return False

    def can_checkin(self):
        return False

    def allowed_transitions(self):
        return ["Available"]


class FaultState(RoomState):
    def get_status(self):
        return "Fault"

    def get_color(self):
        return "#ff4444"

    def can_book(self):
        return False

    def can_checkin(self):
        return False

    def allowed_transitions(self):
        return ["Maintenance", "Available"]


class RoomContext:
    """Context class that holds the current state of a room."""

    STATE_MAP = {
        "Available": AvailableState,
        "In Use": InUseState,
        "Maintenance": MaintenanceState,
        "Fault": FaultState
    }

    def __init__(self, room_name, status="Available"):
        self.room_name = room_name
        self._state = self.STATE_MAP.get(status, AvailableState)()

    @property
    def state(self):
        return self._state

    def get_status(self):
        return self._state.get_status()

    def get_color(self):
        return self._state.get_color()

    def can_book(self):
        return self._state.can_book()

    def can_checkin(self):
        return self._state.can_checkin()

    def transition_to(self, new_status):
        if new_status in self._state.allowed_transitions():
            self._state = self.STATE_MAP[new_status]()
            return True
        return False

    def force_transition(self, new_status):
        if new_status in self.STATE_MAP:
            self._state = self.STATE_MAP[new_status]()
            return True
        return False


if __name__ == "__main__":
    room = RoomContext("A101", "Available")
    print("Room:", room.room_name, "Status:", room.get_status(), "Can Book:", room.can_book())

    room.transition_to("In Use")
    print("Status:", room.get_status(), "Can Book:", room.can_book())

    room.transition_to("Fault")
    print("Status:", room.get_status(), "Allowed:", room.state.allowed_transitions())

    result = room.transition_to("In Use")
    print("Transition to In Use:", result)

    room.transition_to("Maintenance")
    print("Status:", room.get_status())

    room.transition_to("Available")
    print("Status:", room.get_status(), "Can Book:", room.can_book())

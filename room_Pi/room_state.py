class RoomState:
    def __init__(self):
        self.status = "Available"

    def set_available(self):
        self.status = "Available"

    def set_in_use(self):
        self.status = "In Use"

    def set_maintenance(self):
        self.status = "Maintenance"

    def set_fault(self):
        self.status = "Fault"

    def get_status(self):
        return self.status

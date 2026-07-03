try:
    from sense_hat import SenseHat
except Exception:
    from sense_emu import SenseHat


class RoomSensor:
    def __init__(self):
        self.sense = SenseHat()

    def get_readings(self):
        temperature_offset = 5.0

        raw_temperature = self.sense.get_temperature()
        calibrated_temperature = raw_temperature - temperature_offset

        return {
        "temperature": round(calibrated_temperature, 2),
        "humidity": round(self.sense.get_humidity(), 2),
        "pressure": round(self.sense.get_pressure(), 2)
    }

    def show_available(self):
        self.sense.clear((0, 255, 0))

    def show_in_use(self):
        self.sense.clear((255, 165, 0))

    def show_maintenance(self):
        self.sense.clear((0, 0, 255))

    def show_fault_warning(self):
        red = (255, 0, 0)
        off = (0, 0, 0)

        pattern = [
            red, red, red, red, red, red, red, red,
            red, off, off, red, red, off, off, red,
            red, off, off, red, red, off, off, red,
            red, red, red, red, red, red, red, red,
            red, red, red, red, red, red, red, red,
            red, off, red, red, red, red, off, red,
            red, red, off, off, off, off, red, red,
            red, red, red, red, red, red, red, red,
        ]

        self.sense.set_pixels(pattern)

    def clear_display(self):
        self.sense.clear()

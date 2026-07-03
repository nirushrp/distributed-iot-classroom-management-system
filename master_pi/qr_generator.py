import qrcode
import os
import json


class QRGenerator:
    """Custom Enhancement: QR Code generation for room check-in tokens.
    Generates QR codes from booking tokens for contactless room access."""

    QR_DIR = os.path.join(os.path.dirname(__file__), 'static', 'qrcodes')

    def __init__(self):
        if not os.path.exists(self.QR_DIR):
            os.makedirs(self.QR_DIR)

    def generate_token_qr(self, token, booking_id, room_name):
        """Generate a QR code image from a booking token.
        The QR code contains JSON with token and room info."""
        qr_data = json.dumps({
            "token": token,
            "booking_id": booking_id,
            "room": room_name
        })

        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=10,
            border=4,
        )
        qr.add_data(qr_data)
        qr.make(fit=True)

        img = qr.make_image(fill_color="black", back_color="white")

        filename = f"qr_booking_{booking_id}.png"
        filepath = os.path.join(self.QR_DIR, filename)
        img.save(filepath)

        return filename, filepath

    def delete_qr(self, booking_id):
        """Delete QR code after token is used or booking cancelled."""
        filename = f"qr_booking_{booking_id}.png"
        filepath = os.path.join(self.QR_DIR, filename)
        if os.path.exists(filepath):
            os.remove(filepath)
            return True
        return False


if __name__ == "__main__":
    gen = QRGenerator()
    filename, filepath = gen.generate_token_qr("abc123testtoken456", 1, "A101")
    print(f"QR code generated: {filepath}")
    print(f"Filename: {filename}")
    print("QR code contains booking token for contactless check-in")

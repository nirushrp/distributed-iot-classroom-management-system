"""
room_qr.py
==========
CUSTOM ENHANCEMENT 3 — QR Code Check-in via Webcam

How it works end-to-end:
  1. When a user books a room, Master Pi generates a one-time token
     (e.g. "A1B2C3D4") and sends it back to Agent Pi.
  2. Agent Pi displays the token as a QR code on its web interface.
     (Agent Pi side — not in this file; see note below.)
  3. The user walks to the Room Pi and holds their phone/screen up to
     the webcam attached to the Room Pi.
  4. QRScanner (this file) runs a background thread that:
       - Opens the webcam with OpenCV
       - Decodes any QR code in the frame using pyzbar
       - Sends the decoded token to Master Pi via socket for validation
       - On success: sets room status → In Use, flashes Sense HAT green
       - On failure: flashes Sense HAT red, logs rejection
  5. Each token is single-use — Master Pi marks it consumed on first use.

Design pattern: Observer Pattern
  QRScanner is the Subject. room_app.py registers a callback (observer)
  via set_on_success() / set_on_failure(). When a scan result arrives,
  the scanner notifies all registered observers without knowing anything
  about Flask, room state, or the Sense HAT. This keeps QRScanner
  completely decoupled from the rest of the system.

Libraries required (install on Pi):
  pip install opencv-python pyzbar --break-system-packages

Note — Agent Pi QR generation (not in this file):
  On the Agent Pi side, after a successful booking the response from
  Master Pi includes the token string. Agent Pi calls:
      import qrcode
      img = qrcode.make(token)
      img.save("static/qr_<token>.png")
  and renders it on the booking confirmation page. The user screenshots
  or keeps the page open and holds it to the Room Pi webcam.
"""

import threading
import time

from room_logger import log_event
from room_socket_client import send_message

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    log_event("WARNING: opencv-python not installed — QR scanner disabled")

try:
    from pyzbar.pyzbar import decode as qr_decode
    PYZBAR_AVAILABLE = True
except ImportError:
    PYZBAR_AVAILABLE = False
    log_event("WARNING: pyzbar not installed — QR scanner disabled")


class QRScanner:
    """
    Background webcam thread that continuously scans for QR codes.

    Observer Pattern — register callbacks via:
        scanner.set_on_success(fn)   # called with token string on valid scan
        scanner.set_on_failure(fn)   # called with token string on invalid scan

    The scanner enforces a SCAN_COOLDOWN between scans so a single held
    QR code doesn't fire hundreds of socket requests per second.
    """

    SCAN_COOLDOWN = 3.0      # seconds to wait after any scan before scanning again
    FRAME_INTERVAL = 0.1     # seconds between frame reads (~10 fps)
    CAMERA_INDEX = 0         # change to 1 if external webcam is on /dev/video1

    def __init__(self):
        self._on_success = None    # callback(token: str)
        self._on_failure = None    # callback(token: str)
        self._running = False
        self._thread = None
        self._last_scan_time = 0.0
        self._scanned_tokens = set()   # in-session dedup (Master Pi is authoritative)

    # ------------------------------------------------------------------
    # Observer registration
    # ------------------------------------------------------------------

    def set_on_success(self, callback):
        """Register a function to call when a valid token is scanned."""
        self._on_success = callback

    def set_on_failure(self, callback):
        """Register a function to call when an invalid token is scanned."""
        self._on_failure = callback

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def start(self):
        """Start the background scanner thread."""
        if not CV2_AVAILABLE or not PYZBAR_AVAILABLE:
            log_event("QR scanner not started — missing cv2 or pyzbar")
            return
        self._running = True
        self._thread = threading.Thread(
            target=self._scan_loop, daemon=True, name="QRScannerThread"
        )
        self._thread.start()
        log_event("QR scanner started — webcam active")

    def stop(self):
        """Stop the background scanner thread."""
        self._running = False
        log_event("QR scanner stopped")

    # ------------------------------------------------------------------
    # Internal scan loop
    # ------------------------------------------------------------------

    def _find_camera(self):
        """
        Try camera indices 0-3.  Returns an opened VideoCapture or None.
        Checks cap.isOpened() AND does a test-read so we skip devices
        that open but cannot actually capture (e.g. /dev/video0 on a Pi
        without a physical camera — produces the V4L2 ioctl error).
        """
        for idx in range(4):
            try:
                cap = cv2.VideoCapture(idx, cv2.CAP_V4L2)
                if not cap.isOpened():
                    cap.release()
                    continue
                ret, frame = cap.read()
                if ret and frame is not None:
                    log_event(f"Webcam found on index {idx}")
                    return cap
                cap.release()
            except Exception:
                pass
        return None

    def _scan_loop(self):
        cap = self._find_camera()

        if cap is None:
            log_event(
                "WARNING: No working webcam found — QR scanner running in "
                "manual-only mode. Use the dashboard token input as fallback."
            )
            self._running = False
            return

        while self._running:
            ret, frame = cap.read()
            if not ret:
                log_event("WARNING: Failed to read webcam frame — retrying")
                time.sleep(1.0)
                continue

            # Skip decoding if still in cooldown period
            now = time.time()
            if now - self._last_scan_time < self.SCAN_COOLDOWN:
                time.sleep(self.FRAME_INTERVAL)
                continue

            # Attempt to decode QR codes in the current frame
            decoded_objects = qr_decode(frame)

            for obj in decoded_objects:
                raw = obj.data.decode("utf-8").strip()
                token = raw.strip()

                # Skip tokens already scanned this session
                if token in self._scanned_tokens:
                    continue

                log_event(f"QR code detected — token: {token}")
                self._last_scan_time = time.time()
                self._validate_token(token)
                break   # process one code per frame burst

            time.sleep(self.FRAME_INTERVAL)

        cap.release()
        log_event("Webcam released")

    # ------------------------------------------------------------------
    # Token validation via Master Pi socket
    # ------------------------------------------------------------------

    def _validate_token(self, token: str):
        """
        Sends the scanned token to Master Pi for validation.

        Master Pi responds with:
            VALID:<booking_id>   — token accepted, marks it consumed
            INVALID              — token not found, expired, or already used
            ERROR:<reason>       — socket/server error
        """
        log_event(f"Sending token to Master Pi for validation: {token}")
        response = send_message(f"VALIDATE_TOKEN:{token}")
        log_event(f"Master Pi response: {response}")

        # Master Pi socket_server returns "Token valid, access granted"
        # or "Invalid or used token" — check for positive keywords
        response_lower = str(response).lower()
        accepted = ("valid" in response_lower and "invalid" not in response_lower)

        if accepted:
            self._scanned_tokens.add(token)
            log_event(f"Token ACCEPTED — {response}")
            if self._on_success:
                self._on_success(token)
        else:
            log_event(f"Token REJECTED — {response}")
            if self._on_failure:
                self._on_failure(token)

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------

    def is_running(self) -> bool:
        return self._running

    @property
    def scan_state(self) -> dict:
        """Expose scanner state to /api/data JSON endpoint."""
        return {
            "running": self._running,
            "last_scan_ago": round(time.time() - self._last_scan_time, 1)
            if self._last_scan_time else None
        }

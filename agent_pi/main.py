# =============================================================
# main.py — Agent Pi Entry Point
# =============================================================

import signal
import sys

from app import create_app
from config import UI_HOST, UI_PORT
from mqtt_handlers import setup_handlers
from utils.logger import setup_logging, get_logger
import mqtt_client

setup_logging()
logger = get_logger("main")


def _handle_shutdown(sig, frame):
    logger.info("Shutdown signal received. Stopping Agent Pi...")
    try:
        mqtt_client.stop()
    except Exception:
        pass
    sys.exit(0)


def main():
    logger.info("=" * 54)
    logger.info("  Agent Pi — PIoT Classroom Management System")
    logger.info("  COSC2674 / COSC2755")
    logger.info("=" * 54)

    setup_handlers()

    try:
        mqtt_client.start(blocking=False)
        logger.info("MQTT listener running.")
    except Exception as exc:
        logger.error("MQTT startup failed (continuing): %s", exc)

    signal.signal(signal.SIGINT, _handle_shutdown)
    signal.signal(signal.SIGTERM, _handle_shutdown)

    logger.info("Starting web UI → http://%s:%s", UI_HOST, UI_PORT)
    app = create_app()
    app.run(host=UI_HOST, port=UI_PORT, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()

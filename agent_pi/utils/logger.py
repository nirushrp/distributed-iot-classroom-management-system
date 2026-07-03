# =============================================================
# utils/logger.py — Centralised Logging Setup
# COSC2674/COSC2755 PIoT Group Assignment
# =============================================================

import logging
import logging.handlers
import os

LOG_FILE     = os.getenv("LOG_FILE", "agent_pi.log")
LOG_LEVEL    = os.getenv("LOG_LEVEL", "INFO").upper()
MAX_BYTES    = 5 * 1024 * 1024  # 5 MB per file
BACKUP_COUNT = 3                 # keep 3 rotated files


def setup_logging() -> None:
    """
    Configure root logger with:
      - StreamHandler       → terminal  (INFO and above)
      - RotatingFileHandler → agent_pi.log (DEBUG and above)
    """
    fmt = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s — %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(fmt)

    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE,
        maxBytes=MAX_BYTES,
        backupCount=BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(fmt)

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)
    root.addHandler(console)
    root.addHandler(file_handler)

    logging.getLogger("paho").setLevel(logging.WARNING)
    logging.getLogger("werkzeug").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Return a named logger."""
    return logging.getLogger(name) 

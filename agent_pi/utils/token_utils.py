# =============================================================
# utils/token_utils.py — JWT Token Utilities
# =============================================================

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from jwt import ExpiredSignatureError, InvalidTokenError

from config import JWT_SECRET, JWT_ALGORITHM, TOKEN_EXPIRY_HOURS

logger = logging.getLogger(__name__)


def create_token(email: str, role: str = "user", extra: Optional[dict] = None) -> str:
    now = datetime.now(tz=timezone.utc)
    expiry = now + timedelta(hours=TOKEN_EXPIRY_HOURS)
    payload = {
        "sub": email,
        "role": role,
        "iat": now,
        "exp": expiry,
        **(extra or {}),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])


def is_token_valid(token: str) -> bool:
    try:
        decode_token(token)
        return True
    except (ExpiredSignatureError, InvalidTokenError, TypeError, ValueError):
        return False


def get_token_payload(token: str) -> Optional[dict]:
    try:
        raw = decode_token(token)
        return {
            "email": raw["sub"],
            "role": raw.get("role", "user"),
            "exp": raw.get("exp"),
            "username": raw.get("username", raw["sub"]),
        }
    except (ExpiredSignatureError, InvalidTokenError, KeyError, TypeError, ValueError) as exc:
        logger.warning("Token validation failed: %s", exc)
        return None

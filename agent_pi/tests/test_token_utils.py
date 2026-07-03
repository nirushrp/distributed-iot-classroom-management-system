# tests/test_token_utils.py

import pytest
from datetime import datetime, timedelta, timezone
from utils.token_utils import (
    create_token, decode_token, is_token_valid, get_token_payload,
)


class TestCreateToken:
    def test_creates_valid_token(self):    assert create_token("a@b.com") is not None
    def test_payload_has_email(self):      assert decode_token(create_token("a@b.com"))["sub"] == "a@b.com"
    def test_payload_has_role(self):       assert decode_token(create_token("a@b.com", role="security"))["role"] == "security"
    def test_extra_claims(self):           assert decode_token(create_token("a@b.com", extra={"username": "Alice"}))["username"] == "Alice"


class TestTokenValidation:
    def test_valid_returns_true(self):     assert is_token_valid(create_token("a@b.com")) is True
    def test_tampered_returns_false(self):
        token = create_token("a@b.com")
        assert is_token_valid(token[:-5] + "XXXXX") is False
    def test_empty_returns_false(self):    assert is_token_valid("") is False
    def test_garbage_returns_false(self):  assert is_token_valid("not.a.token") is False
    def test_expired_returns_false(self):
        import jwt, config
        payload = {"sub": "a@b.com", "role": "user",
                   "iat": datetime.now(tz=timezone.utc) - timedelta(hours=5),
                   "exp": datetime.now(tz=timezone.utc) - timedelta(hours=3)}
        assert is_token_valid(jwt.encode(payload, config.JWT_SECRET, algorithm=config.JWT_ALGORITHM)) is False


class TestGetTokenPayload:
    def test_returns_dict(self):           assert get_token_payload(create_token("u@rmit.edu.au", role="security")) is not None
    def test_invalid_returns_none(self):   assert get_token_payload("bad.token") is None
    def test_username_in_payload(self):
        p = get_token_payload(create_token("a@b.com", extra={"username": "Bob"}))
        assert p["username"] == "Bob"

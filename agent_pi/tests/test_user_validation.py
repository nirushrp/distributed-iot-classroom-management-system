import pytest
from utils.validators import (
    validate_email,
    validate_password
)

# ========================================
# USER INPUT VALIDATION TESTS
# ========================================

def test_valid_email():
    assert validate_email("student@rmit.edu.au") is None

def test_invalid_email():
    assert validate_email("invalid-email") == "Invalid email address."

# ========================================
# PASSWORD VALIDATION TESTS
# ========================================

def test_valid_password():
    assert validate_password("Password123") is None

def test_short_password():
    assert validate_password("123") == "Password must be at least 8 characters."

# ========================================
# REGISTRATION FORM VALIDATION TESTS
# ========================================

def test_registration_form_valid():

    data = {
        "name": "Vishnu",
        "email": "vishnu@rmit.edu.au",
        "password": "Password123"
    }

    assert validate_email(data["email"]) is None
    assert validate_password(data["password"]) is None

def test_registration_form_invalid_email():

    data = {
        "name": "Vishnu",
        "email": "wrong-email",
        "password": "Password123"
    }

    assert validate_email(data["email"]) == "Invalid email address."

def test_registration_form_invalid_password():

    data = {
        "name": "Vishnu",
        "email": "vishnu@rmit.edu.au",
        "password": "123"
    }

    assert validate_password(data["password"]) == "Password must be at least 8 characters."

# ========================================
# LOGIN FORM VALIDATION TESTS
# ========================================

def test_login_form_valid():

    email = "user@rmit.edu.au"
    password = "Password123"

    assert validate_email(email) is None
    assert validate_password(password) is None

def test_login_form_invalid():

    email = "wrong-email"
    password = "123"

    assert validate_email(email) == "Invalid email address."
    assert validate_password(password) == "Password must be at least 8 characters."

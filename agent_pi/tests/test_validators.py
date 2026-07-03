# tests/test_validators.py

import pytest
from utils.validators import (
    validate_full_name, validate_email, validate_password,
    validate_student_id, validate_registration,
    validate_date, validate_time_slot, validate_booking_inputs,
    validate_fault_description, validate_room_id,
)


class TestNameValidation:
    def test_valid_passes(self):        assert validate_full_name("Jane Smith") is None
    def test_empty_fails(self):         assert validate_full_name("") is not None
    def test_single_char_fails(self):   assert validate_full_name("A") is not None


class TestEmailValidation:
    def test_valid_passes(self):        assert validate_email("jane@student.rmit.edu.au") is None
    def test_no_at_fails(self):         assert validate_email("notanemail") is not None
    def test_empty_fails(self):         assert validate_email("") is not None


class TestPasswordValidation:
    def test_valid_passes(self):        assert validate_password("SecurePass1") is None
    def test_too_short_fails(self):     assert validate_password("short") is not None
    def test_no_digit_fails(self):      assert validate_password("NoDigitHere") is not None


class TestStudentIDValidation:
    def test_valid_passes(self):        assert validate_student_id("s3901234") is None
    def test_too_short_fails(self):     assert validate_student_id("ab") is not None
    def test_special_chars_fail(self):  assert validate_student_id("s390!234") is not None


class TestRegistrationValidation:
    def test_all_valid(self):
        assert validate_registration("Jane Smith", "jane@rmit.edu.au", "Pass1234", "s3901234") is None
    def test_stops_at_first_error(self):
        assert "Full name" in validate_registration("", "jane@rmit.edu.au", "Pass1234", "s3901234")


class TestBookingValidation:
    def test_future_date_passes(self, future_date):   assert validate_date(future_date) is None
    def test_past_date_fails(self):                   assert validate_date("2020-01-01") is not None
    def test_valid_slot_passes(self):                 assert validate_time_slot("09:00", "11:00") is None
    def test_end_before_start_fails(self):            assert validate_time_slot("11:00", "09:00") is not None
    def test_too_short_fails(self):                   assert validate_time_slot("09:00", "09:15") is not None
    def test_30_min_passes(self):                     assert validate_time_slot("09:00", "09:30") is None


class TestMiscValidation:
    def test_valid_room_id(self):         assert validate_room_id("B203") is None
    def test_empty_room_id(self):         assert validate_room_id("") is not None
    def test_valid_fault_desc(self):      assert validate_fault_description("Projector broken") is None
    def test_short_fault_desc(self):      assert validate_fault_description("bad") is not None

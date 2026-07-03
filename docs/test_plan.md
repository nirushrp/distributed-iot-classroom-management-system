# Test Plan

## Testing Framework

The project uses **pytest** for automated unit testing.

The testing suite validates the major functionalities of the Distributed IoT Classroom Management System, including Room Pi, Agent Pi, and Master Pi components.

---

# Testing Objectives

The objective of testing is to ensure:

* Correct room state behaviour
* Reliable socket communication
* Valid MQTT message formatting
* Proper booking logic
* Secure QR/token validation
* Stable error handling
* Correct user validation
* Reliable AI enhancement functionality

---

# Components Tested

## 1. Room Pi

### Tests Included

```text
test_room_state.py
test_socket_messages.py
test_error_handling.py
```

### Coverage

* Room state transitions
* Socket message formatting
* Fault reporting
* Error handling
* Invalid responses
* Connection failures

### Result

```text
12 tests passed successfully
```

---

## 2. Agent Pi

### Tests Included

```text
test_user_validation.py
test_booking_routes.py
test_security_dashboard.py
test_auth_service.py
test_booking_service.py
test_mqtt_handlers.py
test_room_service.py
test_token_utils.py
test_validators.py
```

### Coverage

* User input validation
* Authentication logic
* Booking validation
* Security dashboard functionality
* MQTT notification handling
* Token generation/validation
* Room service behaviour

---

## 3. Master Pi

### Tests Included

```text
test_authentication.py
test_booking_logic.py
test_qr_generation.py
test_socket_server.py
test_database_utils.py
```

### Coverage

* QR generation
* Database operations
* Booking management
* Socket server communication
* Authentication validation

---

# Required Assignment Coverage

The test suite covers the required assignment criteria:

* User input validation
* Authentication and booking logic
* Socket and MQTT message correctness
* Room state transitions
* Error and exception handling

---

# Additional Feature Tested

## AI Anomaly Detection

The project additionally tests the AI anomaly detection enhancement implemented using Isolation Forest.

This enhancement was selected because it is one of the most technically advanced custom features in the project.

The tests validate:

* Normal sensor baseline learning
* Anomaly prediction
* Fault detection triggering
* Response behaviour after anomaly detection

---

# How to Run Tests

## Run All Tests

```bash
python3 -m pytest
```

---

## Run Room Pi Tests

```bash
cd room_Pi
python3 -m pytest tests/
```

---

## Run Agent Pi Tests

```bash
cd agent_pi
python3 -m pytest tests/
```

---

## Run Master Pi Tests

```bash
cd master_pi
python3 -m pytest tests/
```

---

# Testing Strategy Justification

The testing strategy focuses on the most critical real-time system components:

* room monitoring
* booking validation
* QR/token access
* communication reliability
* error handling

Unit testing was selected because it allows isolated testing of system logic without requiring all Raspberry Pis to run simultaneously.

This improves reliability, debugging efficiency, and system maintainability.

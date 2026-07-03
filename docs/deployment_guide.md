# Deployment Guide

# Distributed IoT Classroom Management System

This guide explains how to deploy and run the full system across multiple Raspberry Pis.

---

# System Requirements

## Hardware

* Raspberry Pi devices
* Sense HAT
* Webcam/USB camera
* WiFi connection
* Power supply

---

## Software

* Python 3
* Flask
* MQTT
* OpenCV
* Pytest
* Scikit-learn

---

# System Architecture

The deployment consists of:

1. Master Pi
2. Agent Pi
3. Room Pi

All devices must connect to the same network.

---

# Step 1 — Clone Repository

```bash
git clone <repository-link>
cd group-assignment-group-24
```

---

# Step 2 — Install Dependencies

## Room Pi

```bash
cd room_Pi
pip install -r requirements.txt
```

---

## Agent Pi

```bash
cd ../agent_pi
pip install -r requirements.txt
```

---

## Master Pi

```bash
cd ../master_pi
pip install -r requirements.txt
```

---

# Step 3 — Configure IP Addresses

## Find IP Address

Run:

```bash
hostname -I
```

Example:

```text
10.132.90.174
```

---

## Update Room Pi

File:

```text
room_Pi/room_socket_client.py
```

Update:

```python
MASTER_IP = "MASTER_PI_IP"
```

---

## Update Agent Pi

File:

```text
agent_pi/.env
```

Update:

```env
MASTER_PI_HOST=MASTER_PI_IP
MASTER_PI_PORT=65432
```

---

# Step 4 — Start Master Pi

```bash
cd master_pi
python3 app.py
```

Start socket server:

```bash
python3 socket_server.py
```

Start MQTT bridge:

```bash
python3 mqtt_bridge.py
```

---

# Step 5 — Start Agent Pi

```bash
cd agent_pi
python3 main.py
```

Open:

```text
http://<AGENT_PI_IP>:5000
```

---

# Step 6 — Start Room Pi

```bash
cd room_Pi
python3 room_app.py
```

Open:

```text
http://<ROOM_PI_IP>:5001
```

---

# Step 7 — Verify Communication

Check:

* Socket communication
* MQTT notifications
* QR validation
* Room status updates
* Fault alerts

---

# Step 8 — Run Unit Tests

```bash
python3 -m pytest
```

---

# Deployment Notes

* All Pis must remain on the same network.
* Master Pi should start before Agent Pi and Room Pi.
* Webcam is required for QR scanning.
* Sense HAT emulator can be used if hardware is unavailable.
* Manual token entry is supported if webcam fails.

---

# Deployment Complete

The Distributed IoT Classroom Management System is now fully deployed and operational.

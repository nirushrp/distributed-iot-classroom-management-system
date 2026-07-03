<div align="center">

# Distributed IoT Classroom Management System
### Raspberry Pi room booking, QR access control and live environmental monitoring

**Team-built project · Portfolio contribution by Nirush Ramakrishnan Ponmony**  
Python · Raspberry Pi · Flask · MQTT · Linux · Socket Programming · Sense HAT

</div>

---

## Overview

A distributed classroom-management application designed for Raspberry Pi devices. The system allows users to discover and book rooms, receive QR/token-based access, check in and out, report faults, and view real-time room conditions.

It connects three specialised services across a local network:

- **Master Pi** — central controller, administrative dashboard, booking coordination, QR generation, reporting, socket services and MQTT integration.
- **Agent Pi** — user and security-facing portal for registration, room search, bookings, check-in/out and fault reporting.
- **Room Pi** — room-side monitoring node that captures environmental data through the Sense HAT and publishes live status updates.

## My contribution

I was responsible for the **Master Pi**, the system's central coordination layer. My work included:

- Building the Flask-based administrator portal
- Implementing the central socket server for device-to-device communication
- Integrating MQTT bridge and publishing flows
- Developing QR-code and token-based access workflows
- Supporting room-state synchronisation and booking coordination
- Building reporting and data visualisation features
- Working with Linux-based Raspberry Pi deployment and multi-device system execution

## Features

- Account registration, login and role-aware access
- Classroom search and room booking
- QR/token-based room access and validation
- Check-in and check-out workflows
- Fault reporting and staff notifications
- Live room condition monitoring
- Temperature, humidity and pressure collection via Sense HAT
- MQTT-based alerts, announcements and status updates
- Socket-based request/response communication between Raspberry Pi nodes
- Administrative reporting and visualisation
- Automated tests across core services

## Architecture

![Distributed IoT system architecture](architecture/final_smart_architecture_no_overlap.png)

```text
Agent Pi  ── socket requests ──►  Master Pi  ◄── socket updates ──  Room Pi
   │                                    │                              │
   └──────────── MQTT notifications ────┴──── MQTT telemetry ──────────┘
```

## Technology stack

| Area | Technologies |
|---|---|
| Application services | Python, Flask |
| Edge hardware | Raspberry Pi, Sense HAT |
| Messaging | MQTT, paho-mqtt |
| Device communication | TCP socket programming |
| Access workflow | QR codes, token validation |
| Data | MySQL connector, local runtime state |
| Reporting | Matplotlib, Pandas |
| Operating environment | Linux / Raspberry Pi OS |
| Quality assurance | pytest |

## Repository structure

```text
.
├── master_pi/      # Central controller, admin portal, MQTT and QR workflow
├── agent_pi/       # User and staff portal
├── room_Pi/        # Room-side monitoring and Sense HAT integration
├── architecture/   # System architecture diagram
├── docs/           # Deployment and test documentation
└── README.md
```

## Local setup

> This repository intentionally excludes credentials, local databases, logs, generated QR codes and virtual environments.

1. Create a Python virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. Install dependencies for the service you want to run:
   ```bash
   cd master_pi
   pip install -r requirements.txt
   ```

3. Configure your own local environment values and device IP addresses.

4. Start the Master Pi services:
   ```bash
   python3 app.py
   python3 socket_server.py
   python3 mqtt_bridge.py
   ```

See the `docs/` directory for deployment and testing information.

## Team acknowledgement

This repository documents a **team-built distributed IoT system**. The implementation was developed collaboratively across the Master Pi, Agent Pi and Room Pi components. This portfolio version highlights my contribution to the Master Pi and central coordination features.

## Skills demonstrated

`Raspberry Pi` · `Linux` · `IoT` · `MQTT` · `Socket Programming` · `Flask` · `Python` · `Sense HAT` · `QR Code Workflows` · `Distributed Systems` · `System Integration` · `Testing`


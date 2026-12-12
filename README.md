# Energy Management System — Distributed Systems Assignment 2

This repository extends the microservices-based Energy Management System from Assignment 1 with **asynchronous communication (RabbitMQ)**, a **Monitoring Microservice**, a **standalone Device Data Simulator**, **event-driven cross-service synchronization**, and **historical hourly energy consumption charts**.

## Architecture Overview

The system consists of loosely coupled, containerized components communicating synchronously over HTTP (via an API Gateway) and asynchronously via RabbitMQ:

- **Frontend (`frontend-client`)**: React Single Page Application with Admin CRUD dashboards and Client historical energy charts (Bar/Line charts by day).
- **API Gateway (`api-gateway`)**: Traefik v2.11 Reverse Proxy handling path-based routing and JWT `ForwardAuth` validation.
- **Authorization Microservice (`auth-service` + `auth-db`)**: Handles credentials, registration, login, JWT validation, and consumes `user.updated` / `user.deleted` events from `auth.sync.queue`.
- **User Management Microservice (`user-service` + `user-db`)**: Manages user profiles and publishes `user.created`, `user.updated`, and `user.deleted` events to `sync.exchange`.
- **Device Management Microservice (`device-service` + `device-db`)**: Manages smart meters and assignments, consumes `user.#` via `device.sync.queue` into `users_replica`, and publishes `device.*` events to `sync.exchange`.
- **Monitoring Microservice (`monitoring-service` + `monitoring-db`)**: Consumes 10-minute telemetry readings from `sensor.data.queue`, aggregates hourly kWh totals idempotently, consumes `device.#` and `user.deleted` via `monitoring.sync.queue`, and serves daily hourly consumption via REST.
- **Message Broker (`rabbitmq`)**: RabbitMQ 4 with Management UI handling both telemetry ingestion (`sensor.data.queue`) and event-based synchronization (`sync.exchange` topic exchange).
- **Device Data Simulator (`device-simulator/`)**: Standalone Python desktop application that generates realistic 10-minute smart meter readings (lower overnight, higher in the evening, small fluctuations) and publishes persistent JSON messages to RabbitMQ.

## Prerequisites

- Docker & Docker Compose
- Python 3.11+ (to run the standalone Device Data Simulator locally)
- Git

## Build and Execution Instructions

### 1. Environment Configuration
Create a `.env` file in the root directory (next to `docker-compose.yaml`):

```env
POSTGRES_USER=admin
AUTH_DB_PASSWORD=secure_auth_pass
USER_DB_PASSWORD=secure_user_pass
DEVICE_DB_PASSWORD=secure_device_pass
MONITORING_DB_PASSWORD=secure_monitoring_pass
JWT_SECRET=your_super_secret_jwt_key
RABBITMQ_USER=user
RABBITMQ_PASS=pass
```

### 2. Start the Containerized Stack
From the project root:

```bash
docker compose up --build -d
```

Check that all services and healthchecks are running:

```bash
docker compose ps
```

### 3. Access Endpoints & Dashboards
- **Web Interface**: `http://localhost`
- **Traefik Dashboard**: `http://localhost:8080`
- **RabbitMQ Management UI**: `http://localhost:15672` (credentials from `.env`)
- **Auth API Docs**: `http://localhost/api/auth/docs`
- **User API Docs**: `http://localhost/api/users/docs`
- **Device API Docs**: `http://localhost/api/devices/docs`
- **Monitoring API Docs**: `http://localhost/api/monitoring/docs`

### 4. Run the Standalone Device Data Simulator
In a separate terminal on the host machine:

```bash
cd device-simulator
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows PowerShell:
# .venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Set a valid `device_id` in `device-simulator/config.json` (or pass `--device-id` on the command line):

- **Real-time 10-minute interval mode (default):**
  ```bash
  python simulator.py --device-id <DEVICE_UUID>
  ```
- **Accelerated demo mode (populates a full 24-hour curve for a specific UTC date):**
  ```bash
  python simulator.py --device-id <DEVICE_UUID> --day 2026-11-26 --interval 0.05 --count 144
  ```

View consumed measurements and hourly aggregations in the Monitoring logs:

```bash
docker compose logs -f monitoring-service
```

### 5. Stop the System
```bash
docker compose down
```
*(Add `-v` only if you want to wipe all PostgreSQL and RabbitMQ volumes.)*

## Database Dump Extraction

While the containers are running, export all four databases (replace `admin` if you changed `POSTGRES_USER` in `.env`):

```bash
mkdir -p db-dumps
docker exec -t auth-db pg_dump -U admin auth_db > db-dumps/auth_dump.sql
docker exec -t user-db pg_dump -U admin user_db > db-dumps/user_dump.sql
docker exec -t device-db pg_dump -U admin device_db > db-dumps/device_dump.sql
docker exec -t monitoring-db pg_dump -U admin monitoring_db > db-dumps/monitoring_dump.sql
```
# Smart Agriculture

An IoT system for soil monitoring and automated irrigation. An ESP32 publishes sensor data over MQTT, a containerised backend stores and serves it, and a web dashboard provides live status, alerts and pump control.

- An ESP32 (simulated in Wokwi) reads soil moisture, temperature and humidity, and controls a pump.
- The dashboard shows live readings, a dry-soil alert and a history chart.
- The pump runs automatically, or by hand from the dashboard (Auto, On, Off).

**All sensor data in this project is simulated.** In Wokwi, a potentiometer stands in for the soil sensor and an LED stands in for the pump. The dashboard footer always shows where the data comes from.

## Architecture

```mermaid
flowchart LR
  subgraph Internet
    W["ESP32 in Wokwi"] <-->|MQTT| P["Public MQTT broker"]
  end
  subgraph Docker["Docker Compose on your computer"]
    M["mosquitto<br>MQTT broker"] <-->|MQTT| B["backend<br>Flask API"]
    S["simulator<br>optional"] <-->|MQTT| M
    B <--> D[("SQLite<br>volume")]
  end
  P <-->|bridge| M
  B <-->|HTTP| U["Web dashboard"]
```

**Sensor data:** the device publishes a JSON message every 3 seconds. Mosquitto passes it to the backend, which checks it and saves it in SQLite. The dashboard asks the API for the newest data every 2 seconds.

**Pump commands:** a dashboard button calls the API, the backend publishes an MQTT command, and the device changes the pump. The next sensor message confirms the new state.

**Why there is a bridge:** Wokwi runs on the internet and cannot reach a broker on your computer. Both sides connect out to a public broker, and Mosquitto copies this project's two topics across.

| Compose service | Purpose |
|---|---|
| `mosquitto` | MQTT broker, with the bridge to the public broker |
| `backend` | Receives readings, stores them, serves the API and dashboard |
| `simulator` | Optional replacement for the ESP32, started only with `--profile sim` |

### MQTT topics

| Topic | Direction | Example payload |
|---|---|---|
| `smartagri/<FARM_ID>/telemetry` | device to backend | `{"soil_moisture":42.5,"temperature":29.1,"humidity":70.2,"pump":"OFF","mode":"AUTO","source":"wokwi"}` |
| `smartagri/<FARM_ID>/pump/set` | backend to device | `{"mode":"ON"}` (or `OFF`, `AUTO`) |

In `AUTO`, the pump starts below 35% moisture and stops at 45%. The gap stops it switching on and off rapidly.

### API

| Request | Result |
|---|---|
| `GET /api/health` | 200 when the backend is connected to MQTT, otherwise 503 |
| `GET /api/latest` | Newest reading, online status and alert |
| `GET /api/history` | Last 60 readings |
| `POST /api/pump` with `{"mode":"ON"}` | Sends a pump command |

## Requirements

- Docker Desktop, or Docker Engine with Compose
- Git
- A web browser (Wokwi runs in the browser)
- Python 3.12 or newer, only to run the tests on your own computer

## Setup

Run all commands in the main project folder, where `docker-compose.yml` is.

```
git clone <your repository URL>
cd smart-agriculture-iot
cp .env.example .env
```

Open `.env` and change `FARM_ID` to something unique, for example `farm-aisyah-4821`.

## Run with the built-in simulator

```
docker compose --profile sim up -d --build
```

Open http://localhost:8000. Readings appear within a few seconds.

## Run with the ESP32 in Wokwi

1. Stop the simulator if it is running, so that only one device sends data:
   `docker compose --profile sim stop simulator`
2. Start the other services: `docker compose up -d --build`
3. Create a new ESP32 (Arduino) project at https://wokwi.com.
4. Replace the contents of `sketch.ino` and `diagram.json` with the files in `firmware/`. Add a file named `libraries.txt` with the contents of `firmware/libraries.txt`.
5. In `sketch.ino`, set `FARM_ID` to the same value as in `.env`.
6. Start the simulation. The serial monitor shows `MQTT connected`, then `Sent {...}`.

## Check that the containers are healthy

```
docker compose ps
```

`mosquitto` and `backend` must show `(healthy)`. http://localhost:8000/api/health must show `"status":"ok"`.

If something is wrong, read the logs: `docker compose logs backend mosquitto`

## Tests

Unit tests and code check:

```
python -m venv .venv
.venv\Scripts\activate          (macOS or Linux: source .venv/bin/activate)
pip install -r requirements-dev.txt
ruff check .
pytest -v
```

End-to-end test of the running containers. It checks that a reading reaches the API and that pump commands reach the device:

```
docker compose --profile sim up -d --build --wait
python scripts/smoke_test.py
```

GitHub Actions runs all of these on every push and pull request. See `.github/workflows/ci.yml`.

## Demonstration

1. Show `docker compose ps` and the dashboard, with Wokwi running beside it.
2. Click the potentiometer in Wokwi and turn it below 35%. The alert appears, the LED lights and the dashboard shows "Watering".
3. Turn it above 45%. The LED goes off and the alert is gone.
4. Press **On** in the dashboard. The LED lights although the soil is wet. Press **Auto** to return.
5. Stop the Wokwi simulation. After 15 seconds the dashboard shows the device as offline.

## Stop

```
docker compose --profile sim down
```

Saved readings stay in a Docker volume. Add `-v` to delete them too.

## Security and limits

- `.env` is never committed. Only `.env.example`, with placeholder values, is in the repository. The project needs no passwords or keys.
- The public broker is open to everyone. Someone who knows the `FARM_ID` could read the data or send commands, so this setup is for demonstration only. A real farm would use a private broker with passwords and TLS.
- The backend rejects messages with missing or impossible values.
- The local broker is not reachable from outside Docker.
- The dashboard has no login, and is meant for use on your own computer.

## Project files

```
firmware/            ESP32 code, wiring and libraries for Wokwi
simulator/           Python stand-in for the ESP32
backend/             Flask API, MQTT client, SQLite storage, dashboard
mosquitto/           MQTT broker configuration
tests/               Unit tests
scripts/             End-to-end test
docs/                Screenshots
.github/workflows/   GitHub Actions workflow
```

## Screenshots

**Live dashboard**

![Dashboard with live readings](docs/screenshots/dashboard.png)

**Dry-soil alert with the pump running**

![Dashboard showing a dry-soil alert](docs/screenshots/dashboard-alert.png)

**ESP32 simulation in Wokwi**

![ESP32 circuit running in Wokwi](docs/screenshots/wokwi.png)

**Containers**

![Healthy Docker containers](docs/screenshots/docker-ps.png)

**CI pipeline**

![Successful GitHub Actions run](docs/screenshots/github-actions.png)

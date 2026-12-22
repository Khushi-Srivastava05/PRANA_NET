# PRANA-NET (SentinelMesh)

Real-time environmental monitoring pipeline built for the `ESP32(3).ino` hardware node:

**ESP32 → MQTT → Python API → SQLite (`sentinelmesh.db`) → React + Vite Dashboard**

The firmware buffers readings locally using **LittleFS** whenever MQTT is unavailable and automatically syncs buffered records on reconnection.

<img width="3150" height="1708" alt="dashboard" src="https://github.com/user-attachments/assets/f0929a52-8abb-44b9-8323-0768e9de9f7e" />


## Project Structure

```text
SentinelMesh_Prototype/
├── backend/
│   ├── main.py              # API server & endpoints
│   ├── mqtt_client.py       # MQTT subscriber
│   ├── database.py          # SQLite persistence layer
│   ├── requirements.txt
│   ├── .env.example
│   └── run_backend.bat
├── frontend/
│   ├── src/                 # api.js, main.jsx, styles.css
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── run_frontend.bat
└── START_HERE.txt
```

## Quick Start

> **Windows shortcut:** Once dependencies and `.env` are set up, you can launch either service with `backend\run_backend.bat` and `frontend\run_frontend.bat`.

### 1. Backend (Terminal 1)

```powershell
cd backend
copy .env.example .env
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Verify at: `http://127.0.0.1:8000/` · `/docs` · `/api/health` · `/api/latest`

### 2. Frontend (Terminal 2)

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` (CORS defaults allow both `localhost:5173` and `127.0.0.1:5173` via `backend/.env`).

## MQTT & Firmware Contract

<img width="3200" height="1765" alt="mqtt-explorer" src="https://github.com/user-attachments/assets/d6b96cba-0e67-41a6-a612-7067d508ce0d" />


| Setting | Value |
| --- | --- |
| Broker | `test.mosquitto.org:1883` |
| Device ID (ESP32) | `PranaNet-Signal_Jammers-ESP32-001` |
| Backend Client ID | `PranaNet-Python-Backend-001` |
| Telemetry Interval | `5 seconds` |
| Backend Wildcard | `sentinelmesh/device/PranaNet-Signal_Jammers-ESP32-001/#` |

**Subscribed Topics** (prefix: `sentinelmesh/device/<DEVICE_ID>/`):
- `telemetry` — periodic sensor & risk payloads
- `alerts` — threshold / active alert events
- `status` — device online/offline state
- `heartbeat` — liveness checks

**Telemetry Fields:**
`deviceId`, `fw`, `timestamp`, `uptimeS`, `bootCount`, `buffered`, `rainRaw`, `rainPercent`, `rainStatus`, `distanceCm`, `waterLevelPercent`, `waterStatus`, `waterRising`, `temperatureC`, `humidityPercent`, `dhtStatus`, `gasRaw`, `gasLevel`, `gasStatus`, `riskLevel`, `sensors`, `activeAlerts`, `wifiRssi`

## Important Notes

- **Keep MQTT Client IDs distinct:** The ESP32 (`PranaNet-Signal_Jammers-ESP32-001`) and Python backend (`PranaNet-Python-Backend-001`) must never share the same client ID.
- **Demo broker warning:** `test.mosquitto.org:1883` is a public, unauthenticated broker intended only for hackathon demos. Switch to an authenticated broker with TLS (configured in `backend/.env`) before production deployment.
- **Gas sensor units:** The MQ-2 value is reported as the firmware's normalized relative percentage, not `ppm`.

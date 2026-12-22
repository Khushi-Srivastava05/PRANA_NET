# SentinelMesh — ESP32 → MQTT → Database → Dashboard

This project is built specifically around the uploaded `ESP32(3).ino` firmware.

## Firmware contract used

The ESP32 publishes:

- Broker: `test.mosquitto.org`
- Port: `1883`
- Device ID: `PranaNet-Signal_Jammers-ESP32-001`
- Telemetry: `sentinelmesh/device/<DEVICE_ID>/telemetry`
- Alerts: `sentinelmesh/device/<DEVICE_ID>/alerts`
- Status: `sentinelmesh/device/<DEVICE_ID>/status`
- Heartbeat: `sentinelmesh/device/<DEVICE_ID>/heartbeat`
- Telemetry interval: 5 seconds

Telemetry fields used by the backend:

`deviceId`, `fw`, `timestamp`, `uptimeS`, `bootCount`, `buffered`,
`rainRaw`, `rainPercent`, `rainStatus`, `distanceCm`,
`waterLevelPercent`, `waterStatus`, `waterRising`, `temperatureC`,
`humidityPercent`, `dhtStatus`, `gasRaw`, `gasLevel`, `gasStatus`,
`riskLevel`, `sensors`, `activeAlerts`, `wifiRssi`.

The firmware already implements local LittleFS buffering while MQTT is unavailable and synchronizes buffered records after reconnection.

## Run backend

Open terminal 1:

```powershell
cd backend
copy .env.example .env
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Test:

- http://127.0.0.1:8000/
- http://127.0.0.1:8000/docs
- http://127.0.0.1:8000/api/health
- http://127.0.0.1:8000/api/latest

## Run frontend

Open terminal 2:

```powershell
cd frontend
npm install
npm run dev
```

Open the Vite URL, normally:

`http://localhost:5173`

## MQTT client ID

The Python backend uses:

`PranaNet-Python-Backend-001`

The ESP32 uses:

`PranaNet-Signal_Jammers-ESP32-001`

They MUST stay different.

## Important

`test.mosquitto.org:1883` is an unauthenticated public MQTT demo broker. It is suitable for a controlled hackathon prototype but should not be treated as a production deployment. For a final deployment, use an authenticated broker and TLS.

The MQ-2 value is displayed as the firmware's normalized relative percentage, not ppm.

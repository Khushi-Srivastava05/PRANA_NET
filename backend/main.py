import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

import database
from mqtt_client import mqtt_status, start_mqtt_background

load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    database.init_db()
    start_mqtt_background()
    yield

app = FastAPI(
    title="SentinelMesh API",
    description="ESP32 → MQTT → database → dashboard backend",
    version="1.0.0",
    lifespan=lifespan,
)

origins = [x.strip() for x in os.getenv(
    "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
).split(",") if x.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"service": "SentinelMesh Backend", "status": "online"}

@app.get("/api/health")
def health():
    return {"status": "online", "mqtt": mqtt_status()}

@app.get("/api/latest")
def api_latest():
    row = database.latest_reading()
    return {"data": row, "message": None if row else "Waiting for ESP32 telemetry"}

@app.get("/api/history")
def api_history(limit: int = Query(60, ge=1, le=500)):
    return {"data": database.history(limit)}

@app.get("/api/alerts")
def api_alerts(limit: int = Query(30, ge=1, le=200)):
    return {"data": database.recent_alerts(limit)}

@app.get("/api/devices")
def api_devices():
    return {"data": database.devices()}

@app.get("/api/stats")
def api_stats():
    return {"data": database.counts(), "mqtt": mqtt_status()}

@app.get("/docs-info")
def docs_info():
    return {"openapi": "/docs"}

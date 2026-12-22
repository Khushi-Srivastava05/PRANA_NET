import json
import sqlite3
from pathlib import Path
from threading import Lock
from typing import Any

DB_PATH = Path(__file__).resolve().parent / "sentinelmesh.db"
_db_lock = Lock()

def connect():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with _db_lock:
        conn = connect()
        conn.executescript("""
        PRAGMA journal_mode=WAL;

        CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            received_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            device_id TEXT NOT NULL,
            timestamp_epoch INTEGER,
            uptime_s INTEGER,
            boot_count INTEGER,
            buffered INTEGER NOT NULL DEFAULT 0,
            rain_raw INTEGER,
            rain_percent REAL,
            rain_status TEXT,
            distance_cm REAL,
            water_level_percent REAL,
            water_status TEXT,
            water_rising INTEGER NOT NULL DEFAULT 0,
            temperature_c REAL,
            humidity_percent REAL,
            dht_status TEXT,
            gas_raw INTEGER,
            gas_level REAL,
            gas_status TEXT,
            risk_level TEXT,
            wifi_rssi INTEGER,
            payload_json TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            received_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            device_id TEXT NOT NULL,
            alert_type TEXT NOT NULL,
            severity TEXT NOT NULL,
            message TEXT NOT NULL,
            risk_level TEXT,
            timestamp_epoch INTEGER,
            buffered INTEGER NOT NULL DEFAULT 0,
            water_level_percent REAL,
            rain_status TEXT,
            gas_level REAL,
            temperature_c REAL,
            payload_json TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS device_status (
            device_id TEXT PRIMARY KEY,
            state TEXT,
            event TEXT,
            fw TEXT,
            outage_seconds INTEGER,
            buffered_records INTEGER,
            timestamp_epoch INTEGER,
            uptime_s INTEGER,
            wifi_state TEXT,
            wifi_rssi INTEGER,
            wifi_ip TEXT,
            mqtt_state TEXT,
            free_heap INTEGER,
            dropped_records INTEGER,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            payload_json TEXT NOT NULL
        );
        """)
        conn.commit()
        conn.close()

def insert_reading(p: dict[str, Any]) -> int:
    with _db_lock:
        conn = connect()
        cur = conn.execute("""
        INSERT INTO readings (
            device_id,timestamp_epoch,uptime_s,boot_count,buffered,
            rain_raw,rain_percent,rain_status,distance_cm,
            water_level_percent,water_status,water_rising,
            temperature_c,humidity_percent,dht_status,
            gas_raw,gas_level,gas_status,risk_level,wifi_rssi,payload_json
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            p.get("deviceId","unknown"), p.get("timestamp"), p.get("uptimeS"),
            p.get("bootCount"), int(bool(p.get("buffered", False))),
            p.get("rainRaw"), p.get("rainPercent"), p.get("rainStatus"),
            p.get("distanceCm"), p.get("waterLevelPercent"), p.get("waterStatus"),
            int(bool(p.get("waterRising", False))), p.get("temperatureC"),
            p.get("humidityPercent"), p.get("dhtStatus"), p.get("gasRaw"),
            p.get("gasLevel"), p.get("gasStatus"), p.get("riskLevel"),
            p.get("wifiRssi"), json.dumps(p, separators=(",", ":"))
        ))
        row_id = cur.lastrowid
        conn.commit()
        conn.close()
        return int(row_id)

def insert_alert(p: dict[str, Any]) -> int:
    with _db_lock:
        conn = connect()
        cur = conn.execute("""
        INSERT INTO alerts (
            device_id,alert_type,severity,message,risk_level,timestamp_epoch,
            buffered,water_level_percent,rain_status,gas_level,temperature_c,payload_json
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            p.get("deviceId","unknown"), p.get("alertType","UNKNOWN"),
            p.get("severity","WARNING"), p.get("message",""),
            p.get("riskLevel"), p.get("timestamp"), int(bool(p.get("buffered", False))),
            p.get("waterLevelPercent"), p.get("rainStatus"), p.get("gasLevel"),
            p.get("temperatureC"), json.dumps(p, separators=(",", ":"))
        ))
        row_id = cur.lastrowid
        conn.commit()
        conn.close()
        return int(row_id)

def upsert_status(p: dict[str, Any]):
    wifi = p.get("wifi") or {}
    with _db_lock:
        conn = connect()
        conn.execute("""
        INSERT INTO device_status (
            device_id,state,event,fw,outage_seconds,buffered_records,timestamp_epoch,
            uptime_s,wifi_state,wifi_rssi,wifi_ip,mqtt_state,free_heap,dropped_records,
            updated_at,payload_json
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,CURRENT_TIMESTAMP,?)
        ON CONFLICT(device_id) DO UPDATE SET
            state=excluded.state,event=excluded.event,fw=excluded.fw,
            outage_seconds=excluded.outage_seconds,buffered_records=excluded.buffered_records,
            timestamp_epoch=excluded.timestamp_epoch,uptime_s=excluded.uptime_s,
            wifi_state=excluded.wifi_state,wifi_rssi=excluded.wifi_rssi,
            wifi_ip=excluded.wifi_ip,mqtt_state=excluded.mqtt_state,
            free_heap=excluded.free_heap,dropped_records=excluded.dropped_records,
            updated_at=CURRENT_TIMESTAMP,payload_json=excluded.payload_json
        """, (
            p.get("deviceId","unknown"), p.get("state"), p.get("event"), p.get("fw"),
            p.get("outageSeconds"), p.get("bufferedRecords"), p.get("timestamp"),
            p.get("uptimeS"), wifi.get("state"), wifi.get("rssi"), wifi.get("ip"),
            p.get("mqtt"), p.get("freeHeap"), p.get("droppedRecords"),
            json.dumps(p, separators=(",", ":"))
        ))
        conn.commit()
        conn.close()

def latest_reading():
    conn = connect()
    row = conn.execute("SELECT * FROM readings ORDER BY id DESC LIMIT 1").fetchone()
    conn.close()
    return dict(row) if row else None

def history(limit=60):
    conn = connect()
    rows = conn.execute(
        "SELECT * FROM readings ORDER BY id DESC LIMIT ?", (int(limit),)
    ).fetchall()
    conn.close()
    return [dict(r) for r in reversed(rows)]

def recent_alerts(limit=30):
    conn = connect()
    rows = conn.execute(
        "SELECT * FROM alerts ORDER BY id DESC LIMIT ?", (int(limit),)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def devices():
    conn = connect()
    rows = conn.execute("""
        SELECT
            ds.*,
            r.risk_level AS latest_risk,
            r.received_at AS latest_reading_at
        FROM device_status ds
        LEFT JOIN readings r
          ON r.id = (
              SELECT MAX(r2.id) FROM readings r2
              WHERE r2.device_id = ds.device_id
          )
        ORDER BY ds.device_id
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def counts():
    conn = connect()
    reading_count = conn.execute("SELECT COUNT(*) FROM readings").fetchone()[0]
    alert_count = conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0]
    conn.close()
    return {"readings": reading_count, "alerts": alert_count}

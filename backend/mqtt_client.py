import json
import os
import threading
import time
from typing import Optional

import paho.mqtt.client as mqtt
from dotenv import load_dotenv

from database import insert_alert, insert_reading, upsert_status

load_dotenv()

BROKER = os.getenv("MQTT_BROKER", "test.mosquitto.org")
PORT = int(os.getenv("MQTT_PORT", "1883"))
USERNAME = os.getenv("MQTT_USERNAME", "")
PASSWORD = os.getenv("MQTT_PASSWORD", "")
TOPIC = os.getenv(
    "MQTT_TOPIC",
    "sentinelmesh/device/PranaNet-Signal_Jammers-ESP32-001/#",
)
CLIENT_ID = os.getenv("MQTT_CLIENT_ID", "PranaNet-Python-Backend-001")

_client: Optional[mqtt.Client] = None
_lock = threading.Lock()
_started = False
_connected = False
_last_error = ""
_last_message_at = None

def mqtt_status():
    return {
        "connected": _connected,
        "broker": BROKER,
        "port": PORT,
        "topic": TOPIC,
        "client_id": CLIENT_ID,
        "last_message_at": _last_message_at,
        "last_error": _last_error,
    }

def _on_connect(client, userdata, flags, reason_code, properties=None):
    global _connected, _last_error
    if int(reason_code) == 0:
        _connected = True
        _last_error = ""
        result, _ = client.subscribe(TOPIC, qos=0)
        if result != mqtt.MQTT_ERR_SUCCESS:
            _last_error = f"Subscribe failed: {result}"
            print("❌", _last_error)
        else:
            print(f"✅ MQTT CONNECTED → {BROKER}:{PORT}")
            print(f"✅ SUBSCRIBED → {TOPIC}")
    else:
        _connected = False
        _last_error = f"Connect failed with reason code {reason_code}"
        print("❌", _last_error)

def _on_disconnect(client, userdata, disconnect_flags, reason_code, properties=None):
    global _connected, _last_error
    _connected = False
    print(f"⚠️ MQTT DISCONNECTED (reason={reason_code}) — reconnecting automatically")

def _parse(payload: bytes):
    return json.loads(payload.decode("utf-8"))

def _on_message(client, userdata, msg):
    global _last_message_at, _last_error
    _last_message_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    try:
        data = _parse(msg.payload)
        topic = msg.topic
        print(f"📡 MQTT → {topic}")

        if topic.endswith("/telemetry"):
            row_id = insert_reading(data)
            print(f"   ✅ telemetry saved to SQLite (reading #{row_id})")

        elif topic.endswith("/alerts"):
            row_id = insert_alert(data)
            print(f"   🚨 alert saved to SQLite (alert #{row_id})")

        elif topic.endswith("/status") or topic.endswith("/heartbeat"):
            upsert_status(data)
            print("   💓 device status saved")

    except Exception as exc:
        _last_error = str(exc)
        print("❌ MQTT message processing error:", exc)

def start_mqtt_background():
    global _client, _started
    with _lock:
        if _started:
            return
        _started = True

    def worker():
        global _client
        while True:
            try:
                client = mqtt.Client(
                    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
                    client_id=CLIENT_ID,
                    protocol=mqtt.MQTTv311,
                )
                if USERNAME:
                    client.username_pw_set(USERNAME, PASSWORD)
                client.on_connect = _on_connect
                client.on_disconnect = _on_disconnect
                client.on_message = _on_message
                client.reconnect_delay_set(min_delay=1, max_delay=30)
                _client = client
                print(f"🔌 Connecting MQTT as {CLIENT_ID}...")
                client.connect(BROKER, PORT, keepalive=60)
                client.loop_forever()
            except Exception as exc:
                global _last_error, _connected
                _connected = False
                _last_error = str(exc)
                print("❌ MQTT worker:", exc)
                time.sleep(5)

    threading.Thread(target=worker, name="mqtt-worker", daemon=True).start()

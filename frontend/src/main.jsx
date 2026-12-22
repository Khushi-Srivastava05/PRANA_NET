import React, { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity, Bell, CloudRain, Droplets, Flame, Gauge,
  Radio, RefreshCw, Server, ShieldAlert, Thermometer,
  Wind, Wifi, WifiOff, Database, CheckCircle2, AlertTriangle
} from "lucide-react";
import {
  AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer,
  CartesianGrid, LineChart, Line
} from "recharts";
import { api } from "./api";
import "./styles.css";

const riskRank = { NORMAL: 0, WARNING: 1, CRITICAL: 2 };

function riskClass(risk = "NORMAL") {
  return risk.toLowerCase();
}

function fmt(v, unit = "") {
  if (v === null || v === undefined || Number.isNaN(Number(v))) return "—";
  return `${Number(v).toFixed(unit === "%" ? 0 : 1)}${unit}`;
}

function timeLabel(row) {
  if (!row?.received_at) return "";
  const d = new Date(row.received_at.replace(" ", "T") + "Z");
  return Number.isNaN(d.getTime()) ? row.received_at.slice(11, 19) : d.toLocaleTimeString([], {hour:"2-digit", minute:"2-digit", second:"2-digit"});
}

function Metric({ icon: Icon, label, value, unit, tone = "" }) {
  return (
    <div className="metric-card">
      <div className={`metric-icon ${tone}`}><Icon size={19}/></div>
      <div>
        <div className="metric-label">{label}</div>
        <div className="metric-value">{value}<span>{unit}</span></div>
      </div>
    </div>
  );
}

function App() {
  const [latest, setLatest] = useState(null);
  const [history, setHistory] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [health, setHealth] = useState(null);
  const [devices, setDevices] = useState([]);
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");
  const [lastRefresh, setLastRefresh] = useState(null);

  async function refresh() {
    try {
      const [l, h, a, he, d, s] = await Promise.all([
        api.latest(), api.history(60), api.alerts(30),
        api.health(), api.devices(), api.stats()
      ]);
      setLatest(l.data);
      setHistory(h.data || []);
      setAlerts(a.data || []);
      setHealth(he);
      setDevices(d.data || []);
      setStats(s.data || {});
      setError("");
      setLastRefresh(new Date());
    } catch (e) {
      setError(e.message);
    }
  }

  useEffect(() => {
    refresh();
    const id = setInterval(refresh, 5000);
    return () => clearInterval(id);
  }, []);

  const risk = latest?.risk_level || "NORMAL";
  const chart = useMemo(() => history.map((r) => ({
    time: timeLabel(r),
    water: r.water_level_percent,
    rain: r.rain_percent,
    gas: r.gas_level,
    temp: r.temperature_c
  })), [history]);

  const criticalAlerts = alerts.filter(a => a.severity === "CRITICAL").length;
  const online = Boolean(health?.mqtt?.connected);
  const device = devices[0];
  const sensorHealth = latest ? [
    ["Rain", latest.rain_status !== "INVALID"],
    ["Ultrasonic", latest.water_status !== "INVALID"],
    ["DHT22", latest.dht_status !== "ERROR"],
    ["MQ-2", !["UNAVAILABLE"].includes(latest.gas_status)]
  ] : [];

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark"><Radio size={22}/></div>
          <div>
            <h1>Prana_Net</h1>
            <p>Environmental Risk Command Center</p>
          </div>
        </div>
        <div className="top-actions">
          <div className={`connection-pill ${online ? "connected" : "offline"}`}>
            {online ? <Wifi size={15}/> : <WifiOff size={15}/>}
            MQTT {online ? "CONNECTED" : "OFFLINE"}
          </div>
          <button className="refresh" onClick={refresh}><RefreshCw size={16}/> Refresh</button>
        </div>
      </header>

      <main>
        {error && (
          <div className="error-banner">
            <AlertTriangle size={18}/>
            Backend unavailable: {error}. Start FastAPI on port 8000.
          </div>
        )}

        <section className="hero">
          <div>
            <div className="eyebrow">LIVE SENSOR NETWORK</div>
            <h2>Situation awareness, in real time.</h2>
            <p>ESP32 → MQTT → database → API → dashboard. Telemetry is refreshed every 5 seconds.</p>
          </div>
          <div className={`risk-badge ${riskClass(risk)}`}>
            <span className="pulse"></span>
            <div><small>OVERALL RISK</small><strong>{risk}</strong></div>
          </div>
        </section>

        <section className="metrics-grid">
          <Metric icon={Droplets} label="Water Level" value={fmt(latest?.water_level_percent)} unit="%" tone="blue"/>
          <Metric icon={CloudRain} label="Rain Intensity" value={fmt(latest?.rain_percent)} unit="%" tone="cyan"/>
          <Metric icon={Thermometer} label="Temperature" value={fmt(latest?.temperature_c)} unit="°C" tone="orange"/>
          <Metric icon={Wind} label="Humidity" value={fmt(latest?.humidity_percent)} unit="%" tone="violet"/>
          <Metric icon={Flame} label="Gas / Smoke" value={fmt(latest?.gas_level)} unit="%" tone="red"/>
          <Metric icon={Gauge} label="Distance" value={fmt(latest?.distance_cm)} unit=" cm" tone="green"/>
        </section>

        <section className="grid-2">
          <div className="panel">
            <div className="panel-head">
              <div><h3>Environmental trend</h3><span>Last {history.length || 0} readings</span></div>
              <Activity size={18}/>
            </div>
            <div className="chart"><ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chart}>
                <defs>
                  <linearGradient id="waterFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#22d3ee" stopOpacity=".38"/>
                    <stop offset="100%" stopColor="#22d3ee" stopOpacity="0"/>
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="#263449" strokeDasharray="3 3"/>
                <XAxis dataKey="time" stroke="#71819b" fontSize={11}/>
                <YAxis stroke="#71819b" fontSize={11}/>
                <Tooltip contentStyle={{background:"#101a2b",border:"1px solid #263449",borderRadius:12}}/>
                <Area type="monotone" dataKey="water" stroke="#22d3ee" fill="url(#waterFill)" name="Water %"/>
                <Line type="monotone" dataKey="rain" stroke="#8b5cf6" dot={false} name="Rain %"/>
                <Line type="monotone" dataKey="gas" stroke="#f97316" dot={false} name="Gas %"/>
              </AreaChart>
            </ResponsiveContainer></div>
          </div>

          <div className="panel">
            <div className="panel-head">
              <div><h3>Thermal profile</h3><span>Temperature & humidity</span></div>
              <Thermometer size={18}/>
            </div>
            <div className="chart"><ResponsiveContainer width="100%" height="100%">
              <LineChart data={chart}>
                <CartesianGrid stroke="#263449" strokeDasharray="3 3"/>
                <XAxis dataKey="time" stroke="#71819b" fontSize={11}/>
                <YAxis stroke="#71819b" fontSize={11}/>
                <Tooltip contentStyle={{background:"#101a2b",border:"1px solid #263449",borderRadius:12}}/>
                <Line type="monotone" dataKey="temp" stroke="#fb923c" strokeWidth={2.5} dot={false} name="°C"/>
              </LineChart>
            </ResponsiveContainer></div>
          </div>
        </section>

        <section className="grid-2 lower">
          <div className="panel">
            <div className="panel-head">
              <div><h3>Actionable alerts</h3><span>{criticalAlerts} critical in recent history</span></div>
              <Bell size={18}/>
            </div>
            <div className="alerts">
              {alerts.length === 0 ? <div className="empty">No alerts received yet.</div> : alerts.slice(0,7).map(a => (
                <div className={`alert-row ${riskClass(a.severity)}`} key={a.id}>
                  <div className="alert-dot"><ShieldAlert size={16}/></div>
                  <div className="alert-copy">
                    <strong>{a.alert_type.replaceAll("_"," ")}</strong>
                    <p>{a.message}</p>
                    <small>{a.severity} · {a.received_at}</small>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="panel">
            <div className="panel-head">
              <div><h3>System health</h3><span>ESP32 and data pipeline</span></div>
              <Server size={18}/>
            </div>
            <div className="health-list">
              <div className="health-row"><span><Radio size={16}/> MQTT broker</span><b className={online ? "ok" : "bad"}>{online ? "CONNECTED" : "OFFLINE"}</b></div>
              <div className="health-row"><span><Database size={16}/> Database</span><b className="ok">ACTIVE</b></div>
              <div className="health-row"><span><Wifi size={16}/> Device Wi-Fi</span><b>{device?.wifi_state || "WAITING"}</b></div>
              {sensorHealth.map(([name, ok]) => (
                <div className="health-row" key={name}><span><CheckCircle2 size={16}/> {name}</span><b className={ok ? "ok" : "bad"}>{ok ? "OK" : "CHECK"}</b></div>
              ))}
            </div>
            <div className="stats-row">
              <div><strong>{stats?.readings ?? 0}</strong><span>readings stored</span></div>
              <div><strong>{stats?.alerts ?? 0}</strong><span>alerts stored</span></div>
              <div><strong>{latest?.buffered ? "SYNCED" : "LIVE"}</strong><span>latest packet</span></div>
            </div>
          </div>
        </section>

        <section className="footer-status">
          <span>Device: <b>{latest?.device_id || "Waiting for ESP32..."}</b></span>
          <span>FW: <b>{device?.fw || "—"}</b></span>
          <span>Last dashboard sync: <b>{lastRefresh ? lastRefresh.toLocaleTimeString() : "—"}</b></span>
        </section>
      </main>
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);

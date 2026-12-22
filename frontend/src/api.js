const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

async function get(path) {
  const res = await fetch(`${API}${path}`);
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return res.json();
}

export const api = {
  latest: () => get("/api/latest"),
  history: (limit = 60) => get(`/api/history?limit=${limit}`),
  alerts: (limit = 30) => get(`/api/alerts?limit=${limit}`),
  devices: () => get("/api/devices"),
  health: () => get("/api/health"),
  stats: () => get("/api/stats"),
};

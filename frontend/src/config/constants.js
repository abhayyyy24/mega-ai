const BASE_HTTP_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
const BASE_WS_URL = import.meta.env.VITE_WS_URL || "ws://localhost:8000";

export const API = {
  http: {
    health: `${BASE_HTTP_URL}/health`,
    roi: `${BASE_HTTP_URL}/api/v1/roi`,
    sessions: `${BASE_HTTP_URL}/api/v1/roi/sessions`,
    snapshot: (sessionId) =>
      `${BASE_HTTP_URL}/api/v1/stream/${sessionId}/snapshot`,
  },
  ws: {
    ingest: (sessionId) =>
      `${BASE_WS_URL}/api/v1/ws/ingest/${sessionId}`,
    stream: (sessionId) =>
      `${BASE_WS_URL}/api/v1/ws/stream/${sessionId}`,
  },
};

export const STREAM = {
  frameRate: 30,
  frameInterval: 1000 / 30,
  jpegQuality: 0.8,
  videoWidth: 640,
  videoHeight: 480,
};

export const ROI = {
  defaultPageSize: 50,
  pollInterval: 3000,
};
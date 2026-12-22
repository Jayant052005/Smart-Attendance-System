/**
 * Runtime Frontend Configuration
 * Connects to the Flask `/api/v1` backend by default when served over HTTP(S).
 * Set `window.__SC_CONFIG__ = { useMockData: true }` (or open via `file://`) for offline preview.
 */

const runtimeOverride = typeof window !== "undefined" && window.__SC_CONFIG__ ? window.__SC_CONFIG__ : {};

const isFileProtocol = typeof window !== "undefined" && window.location.protocol === "file:";
const isLocalHost =
  typeof window !== "undefined" &&
  (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1") &&
  window.location.port !== "5000";
const defaultApiBaseUrl = isLocalHost
  ? `${window.location.protocol}//${window.location.hostname}:5000/api/v1`
  : "/api/v1";

export const APP_CONFIG = {
  apiBaseUrl: runtimeOverride.apiBaseUrl || defaultApiBaseUrl,
  requestTimeoutMs: Number(runtimeOverride.requestTimeoutMs) || 10000,
  timezone: runtimeOverride.timezone || "Asia/Kolkata",
  institutionName: runtimeOverride.institutionName || "Smart College",
  useMockData:
    typeof runtimeOverride.useMockData === "boolean"
      ? runtimeOverride.useMockData
      : isFileProtocol
};

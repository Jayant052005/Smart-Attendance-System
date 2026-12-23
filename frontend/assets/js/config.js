/**
 * Runtime Frontend Configuration
 * Connects to the Flask `/api/v1` backend by default when served over HTTP(S).
 * Set `window.__SC_CONFIG__ = { useMockData: true }` (or open via `file://`) for offline preview.
 */

const runtimeOverride = typeof window !== "undefined" && window.__SC_CONFIG__ ? window.__SC_CONFIG__ : {};

const isFileProtocol = typeof window !== "undefined" && window.location.protocol === "file:";
const defaultApiBaseUrl =
  typeof window !== "undefined" && window.location.port === "5500"
    ? `${window.location.protocol}//${window.location.hostname}:5000/api/v1`
    : "/api/v1";

export const APP_CONFIG = {
  apiBaseUrl: runtimeOverride.apiBaseUrl || defaultApiBaseUrl,
  requestTimeoutMs: Number(runtimeOverride.requestTimeoutMs) || 25000,
  timezone: runtimeOverride.timezone || "Asia/Kolkata",
  institutionName: runtimeOverride.institutionName || "Smart College",
  useMockData:
    typeof runtimeOverride.useMockData === "boolean"
      ? runtimeOverride.useMockData
      : isFileProtocol
};

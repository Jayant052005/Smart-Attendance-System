/**
 * Runtime Frontend Configuration
 * Production deployments disable mock data automatically on non-local hosts
 * or when `window.__SC_CONFIG__` sets `useMockData: false`.
 */

const runtimeOverride = typeof window !== "undefined" && window.__SC_CONFIG__ ? window.__SC_CONFIG__ : {};

const isLocalDevHost =
  typeof window !== "undefined" &&
  (window.location.protocol === "file:" ||
    window.location.hostname === "localhost" ||
    window.location.hostname === "127.0.0.1");

export const APP_CONFIG = {
  apiBaseUrl: runtimeOverride.apiBaseUrl || "/api/v1",
  requestTimeoutMs: Number(runtimeOverride.requestTimeoutMs) || 10000,
  timezone: runtimeOverride.timezone || "Asia/Kolkata",
  institutionName: runtimeOverride.institutionName || "Smart College",
  useMockData:
    typeof runtimeOverride.useMockData === "boolean"
      ? runtimeOverride.useMockData
      : isLocalDevHost
};

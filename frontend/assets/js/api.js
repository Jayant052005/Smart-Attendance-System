/**
 * API Integration Boundary
 * Single HTTP client module for backend communication.
 * Handles timeouts, 401 session expiry, 403 access denial, validation field errors,
 * network failures, 5xx errors, and file downloads without storing tokens in localStorage.
 */

import { APP_CONFIG } from "./config.js";
import { showToast } from "./components/feedback.js";
import { showFieldError } from "./forms.js";

export const API_CONFIG = {
  get baseUrl() {
    return APP_CONFIG.apiBaseUrl;
  },
  get timeoutMs() {
    return APP_CONFIG.requestTimeoutMs;
  }
};

const CSRF_STORAGE_KEY = "sc_csrf_token";
const UNSAFE_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);

function readCookie(name) {
  if (typeof document === "undefined" || !document.cookie) return "";
  const prefix = `${name}=`;
  const parts = document.cookie.split(";");
  for (const part of parts) {
    const trimmed = part.trim();
    if (trimmed.startsWith(prefix)) {
      return decodeURIComponent(trimmed.slice(prefix.length));
    }
  }
  return "";
}

function getCachedCsrfToken() {
  const cookieToken = readCookie(CSRF_STORAGE_KEY);
  if (cookieToken) return cookieToken;
  try {
    return window.sessionStorage?.getItem(CSRF_STORAGE_KEY) || "";
  } catch {
    return "";
  }
}

export function setStoredCsrfToken(token) {
  if (!token) return;
  try {
    window.sessionStorage?.setItem(CSRF_STORAGE_KEY, token);
  } catch {
    // Ignore storage access errors in restricted contexts.
  }
}

export function clearStoredCsrfToken() {
  try {
    window.sessionStorage?.removeItem(CSRF_STORAGE_KEY);
  } catch {
    // Ignore storage access errors.
  }
}

async function ensureCsrfToken(signal) {
  const existing = getCachedCsrfToken();
  if (existing) return existing;

  const csrfResp = await fetch(`${API_CONFIG.baseUrl}/auth/csrf`, {
    method: "GET",
    credentials: "include",
    signal
  });
  if (!csrfResp.ok) return "";
  const csrfPayload = await csrfResp.json().catch(() => null);
  const token = csrfPayload?.csrfToken || readCookie(CSRF_STORAGE_KEY) || "";
  if (token) setStoredCsrfToken(token);
  return token;
}

export class ApiError extends Error {
  constructor(message, status, details = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.details = details;
    this.code = details?.code || null;
    this.fieldErrors = details?.fieldErrors || null;
  }

  get isUnauthorized() {
    return this.status === 401;
  }

  get isForbidden() {
    return this.status === 403;
  }

  get isValidation() {
    return this.status === 400 || this.status === 422;
  }

  get isServerError() {
    return this.status >= 500;
  }

  get isNetworkError() {
    return this.status === 0 || this.status === 408;
  }
}

/**
 * Builds a query string from non-empty filter values.
 * @param {Record<string, string|number|boolean|null|undefined>} params
 */
export function buildQueryString(params = {}) {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && String(value).trim() !== "") {
      qs.set(key, String(value).trim());
    }
  });
  const encoded = qs.toString();
  return encoded ? `?${encoded}` : "";
}

/**
 * Performs an HTTP request against the configured backend API.
 * Uses cookie/session credentials (`credentials: "include"`).
 * @param {string} endpoint
 * @param {RequestInit & { redirectOn401?: boolean }} options
 * @returns {Promise<any>}
 */
export async function apiRequest(endpoint, options = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), API_CONFIG.timeoutMs);
  const { redirectOn401 = true, ...fetchOptions } = options;

  const method = String(fetchOptions.method || "GET").toUpperCase();
  const headers = {
    ...(fetchOptions.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
    ...(fetchOptions.headers || {})
  };

  try {
    if (UNSAFE_METHODS.has(method) && endpoint !== "/auth/login" && !headers["X-CSRF-Token"]) {
      const csrfToken = await ensureCsrfToken(controller.signal);
      if (csrfToken) headers["X-CSRF-Token"] = csrfToken;
    }

    const response = await fetch(`${API_CONFIG.baseUrl}${endpoint}`, {
      ...fetchOptions,
      method,
      headers,
      credentials: "include",
      signal: controller.signal
    });

    const contentType = response.headers.get("content-type") || "";
    const payload = contentType.includes("application/json")
      ? await response.json().catch(() => null)
      : await response.text().catch(() => null);

    if (response.ok && payload && typeof payload === "object" && payload.csrfToken) {
      setStoredCsrfToken(payload.csrfToken);
    }
    if (response.status === 401 || (response.ok && endpoint === "/auth/logout")) {
      clearStoredCsrfToken();
    }

    if (!response.ok) {
      const defaultMsg =
        response.status === 401
          ? "Your session has expired. Please sign in again."
          : response.status === 403
            ? "Access denied. You do not have permission for this resource."
            : response.status >= 500
              ? "Server error occurred. Please try again shortly."
              : `Request failed with status ${response.status}`;

      const message = (payload && typeof payload === "object" && payload.message) || defaultMsg;
      const err = new ApiError(message, response.status, payload && typeof payload === "object" ? payload : null);

      if (err.isUnauthorized && redirectOn401 && !window.location.pathname.endsWith("/login.html")) {
        window.location.replace("login.html?reason=session-expired");
      }

      throw err;
    }

    return payload;
  } catch (error) {
    if (error.name === "AbortError") {
      throw new ApiError("Request timed out. Please check your connection and try again.", 408);
    }
    if (error instanceof ApiError) {
      throw error;
    }
    throw new ApiError("Network error. Unable to reach the server.", 0, error);
  } finally {
    clearTimeout(timer);
  }
}

/**
 * Downloads a binary/CSV file from a backend export endpoint.
 * @param {string} endpoint
 * @param {string} fallbackFilename
 */
export async function apiDownloadFile(endpoint, fallbackFilename = "export.csv") {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), API_CONFIG.timeoutMs);

  try {
    const response = await fetch(`${API_CONFIG.baseUrl}${endpoint}`, {
      method: "GET",
      credentials: "include",
      signal: controller.signal
    });

    if (!response.ok) {
      if (response.status === 401 && !window.location.pathname.endsWith("/login.html")) {
        window.location.replace("login.html?reason=session-expired");
      }
      throw new ApiError(
        response.status === 403
          ? "You do not have permission to export this report."
          : "Unable to export report from the server.",
        response.status
      );
    }

    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = fallbackFilename;
    link.click();
    URL.revokeObjectURL(url);
  } catch (error) {
    if (error.name === "AbortError") {
      throw new ApiError("Export request timed out.", 408);
    }
    if (error instanceof ApiError) throw error;
    throw new ApiError("Network error during export.", 0, error);
  } finally {
    clearTimeout(timer);
  }
}

/**
 * Maps API errors (401, 403, field validation, 5xx, network) to user-facing feedback.
 * Preserves form input on recoverable errors.
 * @param {unknown} error
 * @param {{ form?: HTMLFormElement|null, fieldMap?: Record<string, string>, title?: string }} opts
 */
export function handleApiError(error, { form = null, fieldMap = {}, title = "Request Failed" } = {}) {
  const err = error instanceof ApiError ? error : new ApiError(error?.message || "Unexpected error.", 0);

  if (err.isValidation && err.fieldErrors && form) {
    Object.entries(err.fieldErrors).forEach(([fieldKey, message]) => {
      const targetId = fieldMap[fieldKey] || fieldKey;
      const input = form.querySelector(`#${CSS.escape(targetId)}`) || form.querySelector(`[name="${CSS.escape(fieldKey)}"]`);
      if (input) showFieldError(input, String(message));
    });
  }

  const toastTitle = err.isForbidden
    ? "Access Denied"
    : err.isUnauthorized
      ? "Session Expired"
      : err.isServerError
        ? "Server Error"
        : err.isNetworkError
          ? "Connection Issue"
          : title;

  showToast({
    title: toastTitle,
    message: err.message,
    type: err.isForbidden || err.isUnauthorized ? "warning" : "danger"
  });

  return err;
}

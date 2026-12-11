/**
 * API Integration Boundary
 * Single HTTP client module for backend communication.
 * Do not hardcode secrets or store sensitive auth tokens in localStorage.
 */

export const API_CONFIG = {
  baseUrl: "/api/v1",
  timeoutMs: 10000
};

export class ApiError extends Error {
  constructor(message, status, details = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.details = details;
  }
}

/**
 * Performs an HTTP request against the configured backend API.
 * Uses cookie/session credentials (`credentials: "include"`) as approved by backend.
 * @param {string} endpoint
 * @param {RequestInit} options
 * @returns {Promise<any>}
 */
export async function apiRequest(endpoint, options = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), API_CONFIG.timeoutMs);

  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {})
  };

  try {
    const response = await fetch(`${API_CONFIG.baseUrl}${endpoint}`, {
      ...options,
      headers,
      credentials: "include",
      signal: controller.signal
    });

    const contentType = response.headers.get("content-type") || "";
    const payload = contentType.includes("application/json")
      ? await response.json().catch(() => null)
      : await response.text().catch(() => null);

    if (!response.ok) {
      const message =
        (payload && payload.message) ||
        `Request failed with status ${response.status}`;
      throw new ApiError(message, response.status, payload);
    }

    return payload;
  } catch (error) {
    if (error.name === "AbortError") {
      throw new ApiError("Request timed out. Please try again.", 408);
    }
    if (error instanceof ApiError) {
      throw error;
    }
    throw new ApiError("Network error. Check your connection.", 0, error);
  } finally {
    clearTimeout(timer);
  }
}

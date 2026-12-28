// Single entry point for local-engine requests: every call gets a timeout,
// network/timeout/HTTP failures are distinguished without message sniffing,
// and payloads are shape-checked before components dereference them in
// render (a malformed response must show an error, not white-screen and
// discard in-session edits).

export class ApiError extends Error {
  constructor(kind, message, status) {
    super(message);
    this.name = "ApiError";
    this.kind = kind; // "network" | "timeout" | "http" | "invalid"
    this.status = status;
  }
}

export const API_BASE = import.meta.env.VITE_DATASENSE_API_URL || "";
export const DEFAULT_TIMEOUT_MS = 60_000;

export async function apiFetch(path, { timeoutMs = DEFAULT_TIMEOUT_MS, signal, ...options } = {}) {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort("timeout"), timeoutMs);
  const onOuterAbort = () => controller.abort(signal?.reason);
  if (signal) {
    if (signal.aborted) controller.abort(signal.reason);
    else signal.addEventListener("abort", onOuterAbort, { once: true });
  }
  try {
    return await fetch(API_BASE + path, { ...options, signal: controller.signal });
  } catch (cause) {
    if (controller.signal.aborted && controller.signal.reason === "timeout") {
      throw new ApiError("timeout", "The local DataSense engine did not respond within " + Math.round(timeoutMs / 1000) + "s. Your workbook and edits are unchanged; try again.");
    }
    if (cause?.name === "AbortError") throw cause; // caller cancelled
    throw new ApiError("network", "The local DataSense engine is not running. Start it with npm run api from the frontend directory.");
  } finally {
    window.clearTimeout(timer);
    if (signal) signal.removeEventListener("abort", onOuterAbort);
  }
}

export async function apiJson(path, options, validate) {
  const response = await apiFetch(path, options);
  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError("http", payload?.detail || "Local engine request failed (" + response.status + ").", response.status);
  }
  if (!payload || typeof payload !== "object") {
    throw new ApiError("invalid", "The local engine returned an unreadable response. Your workbook and edits are unchanged.");
  }
  if (validate) validate(payload);
  return payload;
}

// Throws ApiError("invalid") unless every dotted path exists with the
// expected type ("object" | "array" | "number" | "string").
export function requireShape(payload, shape, what = "response") {
  for (const [path, type] of Object.entries(shape)) {
    let value = payload;
    for (const key of path.split(".")) value = value?.[key];
    const ok = type === "array" ? Array.isArray(value)
      : type === "object" ? Boolean(value) && typeof value === "object" && !Array.isArray(value)
      : typeof value === type;
    if (!ok) {
      throw new ApiError("invalid", "The local engine returned an unexpected " + what + " (missing " + path + "). Your workbook and edits are unchanged.");
    }
  }
  return payload;
}

export function friendlyApiError(error, fallback) {
  if (error instanceof ApiError) return error.message;
  return error?.message || fallback;
}

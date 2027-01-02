/**
 * Lightweight BugSense API client connecting frontend/src/ to the FastAPI backend.
 * Preserves existing localStorage keys and dispatches deduplicated account sync events.
 */

export const TOKEN_STORAGE_KEY = "bugsenseToken";
export const LOGGED_IN_KEY = "bugsenseLoggedIn";
export const ACCOUNT_STORAGE_KEY = "bugsenseAccount";

export class ApiError extends Error {
  constructor(message, status = 0, errors = null, data = null) {
    super(message || "Request failed.");
    this.name = "ApiError";
    this.status = status;
    this.errors = errors;
    this.data = data;
  }
}

export function getAuthToken() {
  try {
    return localStorage.getItem(TOKEN_STORAGE_KEY) || "";
  } catch {
    return "";
  }
}

export function setAuthToken(token) {
  try {
    if (token) {
      localStorage.setItem(TOKEN_STORAGE_KEY, token);
      localStorage.setItem(LOGGED_IN_KEY, "true");
    } else {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      localStorage.removeItem(LOGGED_IN_KEY);
    }
  } catch {
    // Ignore storage quota / privacy mode errors
  }
}

export function isAuthenticated() {
  return Boolean(getAuthToken());
}

function sanitizeAccountForStorage(account) {
  if (!account || typeof account !== "object") return null;
  const sanitized = { ...account };
  delete sanitized.leaderUsername;
  delete sanitized.leaderPassword;
  delete sanitized.sharedPassword;
  delete sanitized.password;
  delete sanitized.password_hash;
  return sanitized;
}

export function getCachedAccount() {
  try {
    const raw = localStorage.getItem(ACCOUNT_STORAGE_KEY);
    if (!raw) return null;
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

export function saveCachedAccount(account) {
  const sanitized = sanitizeAccountForStorage(account);
  try {
    const prevRaw = localStorage.getItem(ACCOUNT_STORAGE_KEY);
    if (!sanitized) {
      if (prevRaw !== null) {
        localStorage.removeItem(ACCOUNT_STORAGE_KEY);
        window.dispatchEvent(new Event("bugsenseAccountUpdated"));
      }
      return;
    }

    const nextRaw = JSON.stringify(sanitized);
    if (prevRaw !== nextRaw) {
      localStorage.setItem(ACCOUNT_STORAGE_KEY, nextRaw);
      window.dispatchEvent(new Event("bugsenseAccountUpdated"));
    }
  } catch {
    // Ignore storage errors
  }
}

export function clearSession() {
  try {
    const hadSession =
      localStorage.getItem(TOKEN_STORAGE_KEY) !== null ||
      localStorage.getItem(LOGGED_IN_KEY) !== null ||
      localStorage.getItem(ACCOUNT_STORAGE_KEY) !== null;
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    localStorage.removeItem(LOGGED_IN_KEY);
    localStorage.removeItem(ACCOUNT_STORAGE_KEY);
    localStorage.removeItem("bugsenseProfile");
    localStorage.removeItem("bugsense_projects");
    if (hadSession) {
      window.dispatchEvent(new Event("bugsenseAccountUpdated"));
    }
  } catch {
    // Ignore storage errors
  }
}

function buildUrl(path, params) {
  if (!params) return path;
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") {
      search.set(key, String(value));
    }
  }
  const qs = search.toString();
  if (!qs) return path;
  return `${path}${path.includes("?") ? "&" : "?"}${qs}`;
}

export async function apiRequest(
  path,
  { method = "GET", body, params, headers = {}, auth = true, skipAuthClear = false } = {}
) {
  const url = buildUrl(path, params);
  const reqHeaders = { ...headers };

  if (auth) {
    const token = getAuthToken();
    if (token) {
      reqHeaders.Authorization = `Bearer ${token}`;
    }
  }

  let fetchBody;
  if (body instanceof FormData) {
    fetchBody = body;
  } else if (body !== undefined) {
    reqHeaders["Content-Type"] = "application/json";
    fetchBody = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(url, {
      method,
      headers: reqHeaders,
      body: fetchBody,
    });
  } catch {
    throw new ApiError(
      "Unable to reach the BugSense backend server. Please verify the API is running.",
      0
    );
  }

  const contentType = response.headers.get("content-type") || "";
  let data = null;
  if (response.status !== 204) {
    if (contentType.includes("application/json")) {
      try {
        data = await response.json();
      } catch {
        data = null;
      }
    } else {
      const text = await response.text().catch(() => "");
      data = text ? { message: text } : null;
    }
  }

  if (!response.ok) {
    if (response.status === 401 && auth && !skipAuthClear) {
      clearSession();
    }
    const msg =
      data?.message ||
      data?.detail ||
      data?.error?.message ||
      `Request failed (${response.status}).`;
    throw new ApiError(msg, response.status, data?.errors || null, data);
  }

  return data;
}

export async function refreshCurrentAccount() {
  if (!getAuthToken()) return null;
  const account = await apiRequest("/api/auth/me");
  saveCachedAccount(account);
  return account;
}

function hasControlChars(str) {
  for (let i = 0; i < str.length; i += 1) {
    const code = str.charCodeAt(i);
    if (code <= 0x1f || code === 0x7f) return true;
  }
  return false;
}

export function sanitizeInternalPath(raw, fallback = "/dashboard") {
  if (typeof raw !== "string") return fallback;
  const value = raw.trim();
  if (
    !value ||
    !value.startsWith("/") ||
    value.startsWith("//") ||
    value.startsWith("/\\") ||
    value.includes("\\") ||
    hasControlChars(value)
  ) {
    return fallback;
  }
  return value;
}

export function sanitizeAvatarUrl(raw) {
  if (typeof raw !== "string") return "";
  const value = raw.trim();
  if (!value) return "";
  if (/^\/uploads\/[A-Za-z0-9._-]+$/.test(value)) {
    return value;
  }
  if (/^data:image\/(?:png|jpeg|jpg|webp);base64,[A-Za-z0-9+/=]+$/i.test(value)) {
    return value;
  }
  return "";
}

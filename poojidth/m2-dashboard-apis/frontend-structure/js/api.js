/*
 * LearnX API service helper (M2-P01).
 * Every screen talks to the backend through this file, so the token,
 * JSON handling and error format are the same everywhere.
 *
 *   import { api } from "/ui/core/js/api.js";
 *   const courses = await api.get("/api/teacher/courses");
 *   await api.get(path, { quiet: true });      no waiting line, for work in the background
 */
import { getToken, clearSession, redirectToLogin } from "./auth.js";
import { serverFault, serverLost, waiting } from "./notice.js";

/* Same origin as the page, because the backend serves the UI. */
export const API_BASE = "";

/* The first field error of a 422 answer in words: "course name: String should have at least 2 characters". */
function firstProblem(list) {
  const [problem] = Array.isArray(list) ? list : [];
  if (!problem?.msg) return "Request validation failed";
  const field = Array.isArray(problem.loc) ? problem.loc.at(-1) : "";
  const text = problem.msg.replace(/^Value error, /, "");
  return typeof field === "string" && field !== "body" && !problem.msg.startsWith("Value error") ? `${field.replaceAll("_", " ")}: ${text}` : text;
}

export class ApiError extends Error {
  constructor(status, detail, requestId) {
    super(typeof detail === "string" ? detail : firstProblem(detail));
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;        // string, or a list of field errors for 422
    this.requestId = requestId;  // matches X-Request-ID in the backend log
  }

  /* Field errors from a 422 response as { fieldName: message }. */
  fieldErrors() {
    if (!Array.isArray(this.detail)) return {};
    const out = {};
    for (const err of this.detail) {
      const field = Array.isArray(err.loc) ? err.loc[err.loc.length - 1] : "form";
      out[field] = err.msg;
    }
    return out;
  }
}

async function request(method, path, { body, form, auth = true, signal, keepalive = false, quiet = keepalive } = {}) {
  const done = quiet ? null : waiting();
  try {
    return await send(method, path, { body, form, auth, signal, keepalive });
  } finally {
    done?.();
  }
}

async function send(method, path, { body, form, auth, signal, keepalive }) {
  const headers = { Accept: "application/json" };
  let payload;
  if (form) {
    payload = form;                       // FormData: the browser sets the boundary
  } else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }
  const token = auth ? getToken() : null;
  if (token) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(API_BASE + path, { method, headers, body: payload, signal, keepalive });
  } catch (networkError) {
    if (networkError.name === "AbortError") throw networkError;
    serverLost();
    throw new ApiError(0, "Cannot reach the LearnX server. Check that the backend is running.", null);
  }

  const requestId = response.headers.get("X-Request-ID");
  if (response.status === 204) return null;

  let data = null;
  const type = response.headers.get("Content-Type") || "";
  if (type.includes("application/json")) {
    data = await response.json();
  } else {
    const text = await response.text();
    data = text ? { detail: text } : null;
  }

  if (!response.ok) {
    if (response.status === 401 && auth) {
      clearSession();
      redirectToLogin("Your session has expired. Please log in again.");
    }
    if (response.status === 500) serverFault((data && data.request_id) || requestId);
    const detail = data && data.detail !== undefined ? data.detail : response.statusText;
    throw new ApiError(response.status, detail, (data && data.request_id) || requestId);
  }
  return data;
}

export const api = {
  get: (path, opts) => request("GET", path, opts),
  post: (path, body, opts = {}) => request("POST", path, { ...opts, body }),
  patch: (path, body, opts = {}) => request("PATCH", path, { ...opts, body }),
  put: (path, body, opts = {}) => request("PUT", path, { ...opts, body }),
  del: (path, opts) => request("DELETE", path, opts),
  upload: (path, formData, opts = {}) => request("POST", path, { ...opts, form: formData }),
};

/** Typed REST API client injecting Three Lines RBAC persona headers & surfacing structured errors. */
import { state } from "./state.js";
import { toast } from "../components/toast.js";

async function request(method, url, body = null) {
  const headers = {
    "X-AssureIQ-Role": state.role,
  };
  if (body !== null) {
    headers["Content-Type"] = "application/json";
  }
  const res = await fetch(url, {
    method,
    headers,
    body: body !== null ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg = data.error || `Request failed (${res.status})`;
    toast(msg, "error");
    const err = new Error(msg);
    err.status = res.status;
    err.code = data.code;
    throw err;
  }
  return data;
}

export const apiGet = (url) => request("GET", url);
export const apiPost = (url, body = {}) => request("POST", url, body);

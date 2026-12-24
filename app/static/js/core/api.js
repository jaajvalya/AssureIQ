/** REST API client that surfaces structured errors and returns to sign-in when the session ends. */
import { toast } from "../components/toast.js";

async function request(method, url, body = null, contentType = "application/json") {
  const headers = {};
  if (body !== null) {
    headers["Content-Type"] = contentType;
  }
  const res = await fetch(url, {
    method,
    headers,
    body: body ?? undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401 || data.code === "PASSWORD_CHANGE_REQUIRED") {
    window.location.replace(`/login.html${window.location.hash}`);
    return new Promise(() => {}); // The page is being replaced, so callers should not continue.
  }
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
export const apiPost = (url, body = {}) => request("POST", url, JSON.stringify(body));
export const apiUpload = (url, file) => request("POST", url, file, "application/octet-stream");

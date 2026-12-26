/** Logs: user activity, connector activity and errors, and the state of the MongoDB copy (administrators only). */
import { apiGet } from "../core/api.js";
import { esc, fmtDateTime } from "../core/formatters.js";

const LEVEL_BADGES = { INFO: "badge-slate", WARNING: "badge-amber", ERROR: "badge-rose", CRITICAL: "badge-rose" };
const CATEGORIES = { auth: "Sign-in", view: "Page views", request: "Changes and refusals", connector: "Connectors", server: "Server" };

function logRow(log) {
  const details = [
    log.username,
    log.ip_address,
    log.duration_ms !== null ? `${Math.round(log.duration_ms)} ms` : "",
    log.request_id ? `Reference ${log.request_id}` : "",
  ].filter(Boolean).join(" · ");
  return `
    <tr>
      <td style="white-space:nowrap;">${fmtDateTime(log.created_at)}</td>
      <td><span class="badge ${LEVEL_BADGES[log.level] || "badge-slate"}">${esc(log.level)}</span></td>
      <td>${esc(CATEGORIES[log.category] || log.category)}</td>
      <td>
        <div style="white-space:pre-wrap;overflow-wrap:anywhere;">${esc(log.message)}</div>
        ${details ? `<span class="cell-sub">${esc(details)}</span>` : ""}
      </td>
    </tr>
  `;
}

function storageLine(m) {
  if (m.state === "off") {
    return `<span class="badge badge-slate">MongoDB: not set up</span> Data and logs are kept in Attestra only. To copy them, set <span class="mono">PRAMAAN_MONGODB_URI</span> on the server.`;
  }
  const waiting = `${m.waiting.toLocaleString()} waiting to be copied`;
  if (m.state === "ok") {
    return `<span class="badge badge-emerald">MongoDB: connected</span> All data, settings and logs · database <span class="mono">${esc(m.database)}</span> · last copied ${fmtDateTime(m.last_success_at)} · ${waiting}`;
  }
  if (m.state === "connecting") return `<span class="badge badge-blue">MongoDB: connecting</span> ${waiting}`;
  return `<span class="badge badge-rose">MongoDB: not copying</span> ${esc(m.message)}. Nothing is lost: ${waiting}.`;
}

export async function renderLogs(container) {
  container.innerHTML = `
    <div class="page-header">
      <div class="page-title-wrap">
        <div class="page-eyebrow">Platform</div>
        <h1 class="page-title">Logs</h1>
        <p class="page-subtitle">Sign-ins, page views, changes, connector activity and errors. Choose the type Page views to see who opened what.</p>
      </div>
      <div class="page-actions"><button class="btn btn-secondary" id="log-refresh">Refresh</button></div>
    </div>
    <div class="card" style="margin-bottom:10px;"><div class="card-body" id="log-storage" style="font-size:13px;"></div></div>
    <div class="card">
      <div class="card-body">
        <div class="form-grid">
          <div class="form-field"><label for="log-level">Level</label>
            <select class="select" id="log-level">
              <option value="">All</option><option value="INFO">Info</option>
              <option value="WARNING">Warning</option><option value="ERROR">Error</option>
            </select></div>
          <div class="form-field"><label for="log-category">Type</label>
            <select class="select" id="log-category">
              <option value="">All</option>
              ${Object.entries(CATEGORIES).map(([id, label]) => `<option value="${id}">${label}</option>`).join("")}
            </select></div>
          <div class="form-field full"><label for="log-q">Search</label>
            <input class="input" id="log-q" placeholder="Message, username, IP address or reference number" /></div>
        </div>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Time</th><th>Level</th><th>Type</th><th>Details</th></tr></thead>
          <tbody id="log-rows"></tbody>
        </table>
      </div>
      <div class="card-body"><button class="btn btn-secondary btn-sm hidden" id="log-more">Load older entries</button></div>
    </div>
  `;

  const byId = (id) => container.querySelector(`#${id}`);
  const rows = byId("log-rows");
  let oldest = "";
  let latestRequest = 0;

  const load = async (older) => {
    const requestNumber = ++latestRequest;
    const params = new URLSearchParams({
      level: byId("log-level").value,
      category: byId("log-category").value,
      q: byId("log-q").value.trim(),
      before: older ? oldest : "",
    });
    const data = await apiGet(`/api/logs?${params}`);
    if (requestNumber !== latestRequest) return; // A newer filter has replaced this one.
    byId("log-storage").innerHTML = storageLine(data.mongodb);
    const html = data.logs.map(logRow).join("");
    if (older) rows.insertAdjacentHTML("beforeend", html);
    else rows.innerHTML = html || `<tr><td colspan="4" class="muted">No log entries match.</td></tr>`;
    if (data.logs.length) oldest = String(data.logs[data.logs.length - 1].id);
    byId("log-more").classList.toggle("hidden", !data.has_more);
  };

  let typing;
  byId("log-q").addEventListener("input", () => {
    clearTimeout(typing);
    typing = setTimeout(() => load(false), 300);
  });
  byId("log-level").addEventListener("change", () => load(false));
  byId("log-category").addEventListener("change", () => load(false));
  byId("log-refresh").addEventListener("click", () => load(false));
  byId("log-more").addEventListener("click", () => load(true));
  await load(false);
}

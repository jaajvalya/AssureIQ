/** Connectors: set up, test and sync the external systems that feed Pramaan (administrators only). */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDateTime, statusBadge } from "../core/formatters.js";
import { state } from "../core/state.js";
import { closeModal, openModal } from "../components/modal.js";
import { toast } from "../components/toast.js";

const REFRESH_MS = 3000;
const SCHEDULES = { 0: "Manual only", 60: "Every hour", 360: "Every 6 hours", 1440: "Every day" };

function setupHint(c) {
  if (c.status === "not_configured") return `Still needed: ${c.missing.join(", ")}${c.has_token ? "" : ", access token"}`;
  if (c.status === "token_missing") return `Set ${c.token_env} on the server, then restart it.`;
  return c.last_run?.message || "Ready. Test the connection, then sync.";
}

function connectorCard(c) {
  const ready = !["not_configured", "token_missing", "running"].includes(c.status);
  return `
    <div class="card" style="margin:0;">
      <div class="card-header">
        <div>
          <h2 class="card-title">${esc(c.name)}</h2>
          <p class="card-desc">${esc(c.purpose)}</p>
        </div>
        ${statusBadge(c.status)}
      </div>
      <div class="card-body" style="display:flex;flex-direction:column;gap:10px;font-size:13px;">
        <div>${esc(c.feeds)}</div>
        <div class="muted" style="overflow-wrap:anywhere;">${esc(setupHint(c))}</div>
        <div class="muted">
          Last successful sync: ${fmtDateTime(c.last_success_at)} · ${c.record_count.toLocaleString()} records · ${esc(SCHEDULES[c.schedule_minutes])}
        </div>
        <div style="display:flex;gap:6px;flex-wrap:wrap;">
          <button class="btn btn-secondary btn-sm" data-setup="${esc(c.id)}">Set up</button>
          <button class="btn btn-secondary btn-sm" data-test="${esc(c.id)}" ${ready ? "" : "disabled"}>Test connection</button>
          <button class="btn btn-primary btn-sm" data-sync="${esc(c.id)}" ${ready ? "" : "disabled"}>Sync now</button>
          ${c.record_count ? `<button class="btn btn-secondary btn-sm" data-records="${esc(c.id)}">View records</button>` : ""}
        </div>
      </div>
    </div>
  `;
}

function runRow(run, names) {
  const changes = run.run_type === "sync" && run.status === "success"
    ? `${run.records_created} new · ${run.records_updated} changed · ${run.records_removed} no longer found`
    : "—";
  return `
    <tr>
      <td style="white-space:nowrap;">${fmtDateTime(run.started_at)}</td>
      <td><strong>${esc(names[run.connector_id] || run.connector_id)}</strong>
        <span class="cell-sub">${run.run_type === "test" ? "Connection test" : "Sync"} · ${esc(run.triggered_by)}</span></td>
      <td>${statusBadge(run.status)}</td>
      <td class="tnum">${changes}</td>
      <td style="overflow-wrap:anywhere;">${esc(run.message)}</td>
    </tr>
  `;
}

function openSetup(c, controls, onSaved) {
  openModal({
    title: `Set up ${c.name}`,
    bodyHtml: `
      <div class="form-grid">
        <div class="form-field full"><label for="cn-url">Address</label>
          <input class="input" id="cn-url" value="${esc(c.base_url)}" placeholder="${esc(c.url_placeholder)}" /></div>
        ${c.fields.map((f) => `
          <div class="form-field full"><label for="cn-${esc(f.key)}">${esc(f.label)}</label>
            <input class="input" id="cn-${esc(f.key)}" data-setting="${esc(f.key)}" value="${esc(c.settings[f.key] || "")}" placeholder="${esc(f.placeholder)}" />
            ${f.help ? `<span class="cell-sub">${esc(f.help)}</span>` : ""}</div>
        `).join("")}
        <div class="form-field"><label for="cn-schedule">Automatic sync</label>
          <select class="select" id="cn-schedule">
            ${Object.entries(SCHEDULES).map(([value, label]) => `<option value="${value}" ${Number(value) === c.schedule_minutes ? "selected" : ""}>${label}</option>`).join("")}
          </select></div>
        <div class="form-field"><label for="cn-control">Keep as evidence for</label>
          <select class="select" id="cn-control">
            <option value="">No control</option>
            ${controls.map((ctl) => `<option value="${esc(ctl.id)}" ${ctl.id === c.control_id ? "selected" : ""}>${esc(ctl.id)} — ${esc(ctl.title)}</option>`).join("")}
          </select></div>
        <div class="form-field full">
          <label>Access token: ${c.has_token ? "found on the server" : "not found on the server"}</label>
          <span class="cell-sub">${esc(c.token_help)} Set it on the server as <span class="mono">${esc(c.token_env)}</span>. Tokens are never entered here or stored in the database.</span>
        </div>
      </div>
    `,
    footerHtml: `<button class="btn btn-secondary" id="cn-cancel">Cancel</button><button class="btn btn-primary" id="cn-save">Save</button>`,
    onMount: () => {
      document.getElementById("cn-cancel").onclick = closeModal;
      document.getElementById("cn-save").onclick = async () => {
        const settings = {};
        document.querySelectorAll("[data-setting]").forEach((input) => { settings[input.dataset.setting] = input.value; });
        await apiPost(`/api/connectors/${c.id}/update`, {
          base_url: document.getElementById("cn-url").value,
          settings,
          schedule_minutes: Number(document.getElementById("cn-schedule").value),
          control_id: document.getElementById("cn-control").value,
        });
        closeModal();
        toast(`${c.name} settings saved.`, "success");
        onSaved();
      };
    },
  });
}

async function openRecords(c) {
  const data = await apiGet(`/api/connectors/${c.id}/records`);
  const title = (r) => (/^https:\/\//.test(r.url)
    ? `<a href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">${esc(r.title)}</a>`
    : esc(r.title));
  openModal({
    title: `${c.name} records`,
    bodyHtml: `
      <p class="muted" style="margin-top:0;">Showing ${data.records.length} of ${data.total}.</p>
      <div class="table-wrap" style="max-height:60vh;overflow:auto;">
        <table class="data-table">
          <thead><tr><th>Record</th><th>Status</th><th>Owner</th><th>Linked to</th></tr></thead>
          <tbody>${data.records.map((r) => `
            <tr>
              <td>${title(r)}<span class="cell-sub mono">${esc(r.external_id)}</span></td>
              <td>${esc(r.status || "—")}${r.present ? "" : `<span class="cell-sub text-rose">No longer found</span>`}</td>
              <td>${esc(r.owner || "—")}</td>
              <td class="mono">${esc(r.linked_id || "—")}</td>
            </tr>`).join("")}
          </tbody>
        </table>
      </div>
    `,
    footerHtml: `<button class="btn btn-secondary" id="cn-close">Close</button>`,
    onMount: () => { document.getElementById("cn-close").onclick = closeModal; },
  });
}

export async function renderConnectors(container) {
  const data = await apiGet("/api/connectors");
  const byId = Object.fromEntries(data.connectors.map((c) => [c.id, c]));
  const names = Object.fromEntries(data.connectors.map((c) => [c.id, c.name]));

  container.innerHTML = `
    <div class="page-header">
      <div class="page-title-wrap">
        <div class="page-eyebrow">Platform</div>
        <h1 class="page-title">Connectors</h1>
        <p class="page-subtitle">Connect the systems that feed Pramaan. Every connector only reads; nothing is changed in the source system.</p>
      </div>
    </div>
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:12px;margin-bottom:12px;">
      ${data.connectors.map(connectorCard).join("")}
    </div>
    <div class="card">
      <div class="card-header"><div>
        <h2 class="card-title">Recent activity</h2>
        <p class="card-desc">Connection tests and syncs, newest first</p>
      </div></div>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Started</th><th>Connector</th><th>Result</th><th>Changes</th><th>Details</th></tr></thead>
          <tbody>${data.runs.map((run) => runRow(run, names)).join("")
            || `<tr><td colspan="5" class="muted">Nothing has run yet.</td></tr>`}</tbody>
        </table>
      </div>
    </div>
  `;

  const isOpen = () => state.route === "connectors" && container.isConnected;
  const refresh = () => (isOpen() ? renderConnectors(container) : undefined);
  const onClick = (name, handler) => container.querySelectorAll(`[data-${name}]`).forEach((button) => {
    button.addEventListener("click", async () => {
      button.disabled = true;
      try {
        await handler(byId[button.dataset[name]]);
      } finally {
        button.disabled = false;
      }
    });
  });

  onClick("setup", (c) => openSetup(c, data.controls, refresh));
  onClick("records", openRecords);
  onClick("test", async (c) => {
    const { run } = await apiPost(`/api/connectors/${c.id}/test`, {});
    toast(`${c.name}: ${run.message}`, run.status === "success" ? "success" : "error");
    await refresh();
  });
  onClick("sync", async (c) => {
    await apiPost(`/api/connectors/${c.id}/sync`, {});
    toast(`${c.name} sync started.`, "success");
    await refresh();
  });

  if (data.connectors.some((c) => c.status === "running")) setTimeout(refresh, REFRESH_MS);
}

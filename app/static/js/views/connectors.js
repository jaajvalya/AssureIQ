/** Connectors: set up, test and sync external systems, and upload files (administrators only). */
import { apiGet, apiPost, apiUpload } from "../core/api.js";
import { esc, fmtDateTime, statusBadge } from "../core/formatters.js";
import { state } from "../core/state.js";
import { closeModal, openModal } from "../components/modal.js";
import { toast } from "../components/toast.js";

const REFRESH_MS = 3000;
const SCHEDULES = { 0: "Manual only", 60: "Every hour", 360: "Every 6 hours", 1440: "Every day" };
const UPLOAD_KINDS = { document: "Document", assets: "Asset list (CSV)", issues: "Issue list (CSV)" };
const UPLOAD_TYPES = ".pdf,.docx,.xlsx,.pptx,.csv,.txt,.png,.jpg,.jpeg";
const MAX_UPLOAD_MB = 10;

function setupHint(c) {
  if (c.status === "not_configured") return `Still needed: ${c.missing.join(", ")}${c.has_token ? "" : `, ${c.token_label.toLowerCase()}`}`;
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
    : "-";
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
            ${controls.map((ctl) => `<option value="${esc(ctl.id)}" ${ctl.id === c.control_id ? "selected" : ""}>${esc(ctl.id)} - ${esc(ctl.title)}</option>`).join("")}
          </select></div>
        <div class="form-field full">
          <label>${esc(c.token_label)}: ${c.has_token ? "found on the server" : "not found on the server"}</label>
          <span class="cell-sub">${esc(c.token_help)} Set it on the server as <span class="mono">${esc(c.token_env)}</span>. Tokens and secrets are never entered here or stored in the database.</span>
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

function uploadCard(uploads) {
  return `
    <div class="card" style="margin:0;">
      <div class="card-header">
        <div>
          <h2 class="card-title">File upload</h2>
          <p class="card-desc">Files and lists from systems without a connector</p>
        </div>
      </div>
      <div class="card-body" style="display:flex;flex-direction:column;gap:10px;font-size:13px;">
        <div>Documents are stored here and can be kept as evidence for a control. CSV lists are added to the asset inventory or to Issues &amp; Remediation.</div>
        <div class="muted">${uploads.length ? `Last upload: ${fmtDateTime(uploads[0].uploaded_at)}` : "Nothing uploaded yet."} · Up to ${MAX_UPLOAD_MB} MB per file</div>
        <div><button class="btn btn-primary btn-sm" id="cn-upload">Upload file</button></div>
      </div>
    </div>
  `;
}

function uploadRow(f) {
  const kb = Math.max(1, Math.round(f.size_bytes / 1024));
  return `
    <tr>
      <td style="white-space:nowrap;">${fmtDateTime(f.uploaded_at)}<span class="cell-sub">${esc(f.uploaded_by)}</span></td>
      <td style="overflow-wrap:anywhere;"><strong>${esc(f.filename)}</strong><span class="cell-sub">${kb.toLocaleString()} KB · ${esc(UPLOAD_KINDS[f.purpose])}</span></td>
      <td>${esc(f.result)}${f.control_id ? `<span class="cell-sub mono">${esc(f.control_id)}</span>` : ""}</td>
      <td><a class="btn btn-secondary btn-xs" href="/api/uploads/${encodeURIComponent(f.id)}/file" download>Download</a></td>
    </tr>
  `;
}

function openUpload(controls, columns, onSaved) {
  openModal({
    title: "Upload file",
    bodyHtml: `
      <div class="form-grid">
        <div class="form-field full"><label for="up-kind">What is it?</label>
          <select class="select" id="up-kind">
            ${Object.entries(UPLOAD_KINDS).map(([value, label]) => `<option value="${value}">${label}</option>`).join("")}
          </select></div>
        <div class="form-field full"><label for="up-file">File</label>
          <input class="input" id="up-file" type="file" accept="${UPLOAD_TYPES}" style="height:auto;padding:6px;" />
          <span class="cell-sub" id="up-help"></span></div>
        <div class="form-field full" id="up-control-field"><label for="up-control">Keep as evidence for</label>
          <select class="select" id="up-control">
            <option value="">No control</option>
            ${controls.map((ctl) => `<option value="${esc(ctl.id)}">${esc(ctl.id)} - ${esc(ctl.title)}</option>`).join("")}
          </select></div>
        <div class="form-field full text-rose" id="up-error" role="alert" style="font-size:13px;overflow-wrap:anywhere;"></div>
      </div>
    `,
    footerHtml: `<button class="btn btn-secondary" id="up-cancel">Cancel</button><button class="btn btn-primary" id="up-save">Upload</button>`,
    onMount: () => {
      const byId = (id) => document.getElementById(id);
      const showKind = () => {
        const cols = columns[byId("up-kind").value];
        byId("up-control-field").style.display = cols ? "none" : "";
        byId("up-file").accept = cols ? ".csv" : UPLOAD_TYPES;
        byId("up-help").textContent = cols
          ? `The first row must name the columns. Required: ${cols[0]}. Optional: ${cols.slice(1).join(", ")}. Uploading a corrected list updates the matching rows.`
          : `PDF, Word, Excel, PowerPoint, CSV, text or image, up to ${MAX_UPLOAD_MB} MB.`;
      };
      byId("up-kind").onchange = showKind;
      showKind();
      byId("up-cancel").onclick = closeModal;
      byId("up-save").onclick = async () => {
        const file = byId("up-file").files[0];
        const error = byId("up-error");
        error.textContent = "";
        if (!file) { error.textContent = "Choose a file first."; return; }
        if (file.size > MAX_UPLOAD_MB * 1024 * 1024) { error.textContent = `This file is larger than ${MAX_UPLOAD_MB} MB.`; return; }
        const kind = byId("up-kind").value;
        const query = new URLSearchParams({ filename: file.name, purpose: kind, control_id: kind === "document" ? byId("up-control").value : "" });
        const save = byId("up-save");
        save.disabled = true;
        try {
          const saved = await apiUpload(`/api/uploads?${query}`, file);
          closeModal();
          toast(`${saved.filename}: ${saved.result}.`, "success");
          onSaved();
        } catch (err) {
          error.textContent = err.message; // Stays on screen, because row errors can be long.
          save.disabled = false;
        }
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
              <td>${esc(r.status || "-")}${r.present ? "" : `<span class="cell-sub text-rose">No longer found</span>`}</td>
              <td>${esc(r.owner || "-")}</td>
              <td class="mono">${esc(r.linked_id || "-")}</td>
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
        <p class="page-subtitle">Connect the systems that feed Attestra, or upload files. Every connector only reads; nothing is changed in the source system.</p>
      </div>
    </div>
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:10px;margin-bottom:10px;">
      ${data.connectors.map(connectorCard).join("")}
      ${uploadCard(data.uploads)}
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
    <div class="card" style="margin-top:10px;">
      <div class="card-header"><div>
        <h2 class="card-title">Uploaded files</h2>
        <p class="card-desc">Newest first</p>
      </div></div>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Uploaded</th><th>File</th><th>Result</th><th></th></tr></thead>
          <tbody>${data.uploads.map(uploadRow).join("")
            || `<tr><td colspan="4" class="muted">Nothing uploaded yet.</td></tr>`}</tbody>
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

  document.getElementById("cn-upload").addEventListener("click", () => openUpload(data.controls, data.upload_columns, refresh));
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

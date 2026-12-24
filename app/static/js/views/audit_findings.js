/** Audit findings: recorded by Internal Audit, acted on by management, closed by Internal Audit. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDate, statusBadge } from "../core/formatters.js";
import { state } from "../core/state.js";
import { RATINGS, byId, formFooter, inputField, options, peopleList, selectField, textArea, wireForm } from "../components/audit_parts.js";
import { openModal } from "../components/modal.js";
import { toast } from "../components/toast.js";

const url = (id, action) => `/api/assurance/findings/${encodeURIComponent(id)}/${action}`;
const isOpen = (f) => !["closed", "no_action"].includes(f.status);

function openNew(data, audits, done) {
  openModal({
    title: "Record a finding",
    bodyHtml: `
      <div class="form-grid">
        ${selectField("au-audit", "Audit", audits.map((e) => [e.title, e.title]), audits.find((e) => e.id === state.auditId)?.title, "full")}
        ${inputField("au-title", "Finding", "", 'placeholder="What is the problem, or what works well?"', "full")}
        ${selectField("au-control", "Control tested", [["", "Choose"], ...data.controls.map((c) => [c.id, `${c.id} ${c.title}`])], "", "full")}
        ${selectField("au-rating", "Rating", [["", "Choose"], ...Object.entries(RATINGS)], "")}
        ${inputField("au-paper", "Workpaper (optional)")}
        ${textArea("au-detail", "What did you find?")}
        ${textArea("au-rec", "Recommendation (optional)")}
      </div>`,
    footerHtml: formFooter("Record finding"),
    onMount: () => wireForm(() => apiPost("/api/assurance/findings", {
      engagement: byId("au-audit").value,
      title: byId("au-title").value,
      control_id: byId("au-control").value,
      rating: byId("au-rating").value,
      workpaper_ref: byId("au-paper").value,
      finding_detail: byId("au-detail").value,
      recommendation: byId("au-rec").value,
    }), (res) => done(`${res.id} recorded.`)),
  });
}

function openRespond(data, f, done) {
  openModal({
    title: `${f.action_plan ? "Change the" : "Agree an"} action for ${f.id}`,
    bodyHtml: `
      <p style="margin:0 0 10px;font-size:13px;"><strong>${esc(f.title)}</strong><br />${esc(f.recommendation || f.finding_detail)}</p>
      <div class="form-grid">
        ${textArea("au-action", "What will be done?", f.action_plan)}
        ${inputField("au-owner", "Owner", f.action_owner ?? f.control_owner, 'list="au-people"')}
        ${inputField("au-due", "Due date", f.due_date, 'type="date"')}
        ${peopleList("au-people", data.people)}
      </div>`,
    footerHtml: formFooter("Save action"),
    onMount: () => wireForm(() => apiPost(url(f.id, "respond"), {
      action_plan: byId("au-action").value, owner: byId("au-owner").value, due_date: byId("au-due").value,
    }), () => done(`Action for ${f.id} saved.`)),
  });
}

function openNote(f, { title, intro, label, button, action, extra = {}, message }, done) {
  openModal({
    title: `${title} ${f.id}`,
    bodyHtml: `<p style="margin:0 0 10px;font-size:13px;"><strong>${esc(f.title)}</strong><br />${esc(intro)}</p><div class="form-grid">${textArea("au-note", label)}</div>`,
    footerHtml: formFooter(button),
    onMount: () => wireForm(() => apiPost(url(f.id, action), { ...extra, note: byId("au-note").value }), () => done(message)),
  });
}

const ACTIONS = {
  complete: (f) => ({ title: "Mark as done:", intro: f.action_plan, label: "What was done?", button: "Mark as done", action: "complete", message: `${f.id} sent to Internal Audit to check.` }),
  close: (f) => ({ title: "Close", intro: f.completion_note, label: "What did you check?", button: "Close finding", action: "check", extra: { outcome: "close" }, message: `${f.id} closed.` }),
  return: (f) => ({ title: "Send back", intro: f.completion_note, label: "What still needs to be done?", button: "Send back", action: "check", extra: { outcome: "return" }, message: `${f.id} sent back to its owner.` }),
};

function buttons(f, canAudit, canManage) {
  const list = [];
  if (canManage && f.status === "awaiting_response") list.push(["respond", "Agree action", "primary"]);
  if (canManage && f.status === "in_progress") list.push(["complete", "Mark as done", "primary"], ["respond", "Change", "secondary"]);
  if (canAudit && f.status === "ready_to_check") list.push(["close", "Close", "primary"], ["return", "Send back", "secondary"]);
  return list.map(([act, label, tone]) => `<button class="btn btn-${tone} btn-xs" data-act="${act}" data-id="${esc(f.id)}">${label}</button>`).join("");
}

function row(f, canAudit, canManage) {
  return `
    <tr>
      <td style="min-width:240px;max-width:360px;">
        <span class="mono text-blue" style="font-weight:700;">${esc(f.id)}</span>${f.workpaper_ref ? ` <span class="mono muted">${esc(f.workpaper_ref)}</span>` : ""}
        <span class="cell-title">${esc(f.title)}</span>
        <span class="cell-sub">${esc(f.finding_detail)}</span>
        ${f.recommendation ? `<span class="cell-sub"><strong>Recommendation:</strong> ${esc(f.recommendation)}</span>` : ""}
      </td>
      <td>${f.platform_area ? `<strong>${esc(f.platform_area)}</strong>` : "–"}<span class="cell-sub mono">${esc(f.control_id)}</span></td>
      <td>${statusBadge(f.rating)}<span class="cell-sub">${esc(f.auditor)}, ${fmtDate(f.recorded_at)}</span></td>
      <td style="min-width:200px;max-width:300px;">${f.action_plan
        ? `${esc(f.action_plan)}<span class="cell-sub">${esc(f.action_owner)}, due ${fmtDate(f.due_date)}</span>${f.completion_note ? `<span class="cell-sub"><strong>Done:</strong> ${esc(f.completion_note)}</span>` : ""}`
        : `<span class="muted">${f.status === "no_action" ? "Not needed" : "None agreed yet"}</span>`}
        ${f.check_note ? `<span class="cell-sub"><strong>Internal Audit:</strong> ${esc(f.check_note)}</span>` : ""}</td>
      <td>${statusBadge(f.status)}${f.overdue ? `<div style="margin-top:3px;"><span class="badge badge-rose">Overdue</span></div>` : ""}</td>
      <td><div style="display:flex;flex-wrap:wrap;gap:5px;width:112px;">${buttons(f, canAudit, canManage)}</div></td>
    </tr>`;
}

export async function renderAuditFindings(container) {
  const data = await apiGet("/api/audit");
  const canAudit = state.user.can_write_auditor_findings;
  const canManage = !state.user.readonly_management;
  const openAudits = data.engagements.filter((e) => !["planning", "closed"].includes(e.stage));
  const open = data.findings.filter(isOpen);
  if (state.dashboardCache) state.dashboardCache.kpis.open_audit_findings = open.length;
  const selected = data.engagements.find((e) => e.id === state.auditId)?.title ?? "";
  const stats = [
    ["Open findings", open.length, ""],
    ["Waiting for an action", open.filter((f) => f.status === "awaiting_response").length, "amber"],
    ["Overdue", open.filter((f) => f.overdue).length, "rose"],
    ["Ready to check", open.filter((f) => f.status === "ready_to_check").length, "blue"],
  ];

  container.innerHTML = `
    <div class="page-header">
      <div class="page-title-wrap">
        <div class="page-eyebrow">Audit</div>
        <h1 class="page-title">Audit Findings</h1>
        <p class="page-subtitle">Internal Audit records and closes findings. Management agrees the action for each one and carries it out.</p>
      </div>
      ${canAudit ? `<div class="page-actions"><button class="btn btn-primary" id="au-new" ${openAudits.length ? "" : 'disabled title="No audit has started yet"'}>Record a finding</button></div>` : ""}
    </div>
    <div class="grid-4" style="margin-bottom:14px;">${stats.map(([label, value, tone]) => `
      <div class="kpi-card"><span class="kpi-label">${label}</span><span class="kpi-value tnum" ${tone && value ? `style="color:var(--${tone}-700);"` : ""}>${value}</span></div>`).join("")}</div>
    <div class="card">
      <div class="card-header">
        <h2 class="card-title">Findings</h2>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <select class="select" id="au-pick" aria-label="Audit" style="max-width:280px;">${options([["", "All audits"], ...data.engagements.map((e) => [e.title, e.title])], selected)}</select>
          <select class="select" id="au-show" aria-label="Status">${options([["open", "Open"], ["", "All"]], "")}</select>
        </div>
      </div>
      <div class="table-wrap"><table class="data-table">
        <thead><tr><th>Finding</th><th>Area</th><th>Rating</th><th>Action</th><th>Status</th><th></th></tr></thead>
        <tbody id="au-rows"></tbody>
      </table></div>
    </div>
  `;

  const showRows = () => {
    const audit = byId("au-pick").value;
    const onlyOpen = byId("au-show").value === "open";
    byId("au-rows").innerHTML = data.findings.filter((f) => (!audit || f.engagement === audit) && (!onlyOpen || isOpen(f)))
      .map((f) => row(f, canAudit, canManage)).join("") || `<tr><td colspan="6" class="muted">No findings to show.</td></tr>`;
  };
  const done = (message) => {
    toast(message, "success");
    renderAuditFindings(container);
  };
  byId("au-pick").addEventListener("change", () => {
    state.auditId = data.engagements.find((e) => e.title === byId("au-pick").value)?.id ?? null;
    showRows();
  });
  byId("au-show").addEventListener("change", showRows);
  showRows();
  byId("au-new")?.addEventListener("click", () => openNew(data, openAudits, done));
  byId("au-rows").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-act]");
    if (!btn) return;
    const f = data.findings.find((x) => x.id === btn.dataset.id);
    if (btn.dataset.act === "respond") openRespond(data, f, done);
    else openNote(f, ACTIONS[btn.dataset.act](f), done);
  });
}

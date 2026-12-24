/** Audit process flow: the stages every audit goes through and where each one stands. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDate } from "../core/formatters.js";
import { state } from "../core/state.js";
import { byId, formFooter, inputField, peopleList, textArea, wireForm } from "../components/audit_parts.js";
import { openModal } from "../components/modal.js";
import { toast } from "../components/toast.js";

const LINKS = {
  fieldwork: [["audit-findings", "Open findings"]],
  findings: [["audit-findings", "Open findings"]],
  reporting: [["audit-report-executive", "Executive report"], ["audit-report-technology", "Technology report"]],
  follow_up: [["audit-findings", "Open findings"]],
  closed: [["audit-report-executive", "Executive report"], ["audit-report-technology", "Technology report"]],
};

function openPlan(data, audit, done) {
  openModal({
    title: audit ? `Edit ${audit.id}` : "Plan an audit",
    bodyHtml: `
      <div class="form-grid">
        ${audit ? `<div class="form-field full"><strong>${esc(audit.title)}</strong></div>` : inputField("au-title", "Audit name", "", "", "full")}
        ${textArea("au-scope", "What will be audited?", audit?.scope)}
        ${inputField("au-lead", "Lead auditor", audit?.lead_auditor ?? state.user.name, 'list="au-people"', "full")}
        ${peopleList("au-people", data.people)}
        ${inputField("au-start", "Start date", audit?.starts_on, 'type="date"')}
        ${inputField("au-end", "End date", audit?.ends_on, 'type="date"')}
      </div>`,
    footerHtml: formFooter(audit ? "Save" : "Plan audit"),
    onMount: () => wireForm(() => apiPost(audit ? `/api/audit/engagements/${encodeURIComponent(audit.id)}/update` : "/api/audit/engagements", {
      ...(audit ? {} : { title: byId("au-title").value }),
      scope: byId("au-scope").value,
      lead_auditor: byId("au-lead").value,
      starts_on: byId("au-start").value,
      ends_on: byId("au-end").value,
    }), () => done(audit ? `${audit.id} saved.` : "Audit planned.")),
  });
}

function auditCard(audit, stages, canAudit) {
  const at = stages.findIndex((s) => s.key === audit.stage);
  const stage = stages[at];
  const next = stages[at + 1];
  return `
    <div class="card" style="margin-bottom:14px;">
      <div class="card-header">
        <div>
          <h2 class="card-title"><span class="mono text-blue">${esc(audit.id)}</span> ${esc(audit.title)}</h2>
          <p class="card-desc">${esc(audit.scope)}</p>
          <p class="card-desc">Lead: ${esc(audit.lead_auditor)} · ${audit.starts_on ? fmtDate(audit.starts_on) : "No start date"} to ${audit.ends_on ? fmtDate(audit.ends_on) : "no end date"} · ${audit.findings} finding${audit.findings === 1 ? "" : "s"}, ${audit.open_findings} open</p>
        </div>
        ${canAudit && next ? `<button class="btn btn-secondary btn-sm" data-edit="${esc(audit.id)}">Edit</button>` : ""}
      </div>
      <div class="card-body">
        <ol class="flow-steps">${stages.map((s, i) => `
          <li class="${i < at || !next ? "done" : i === at ? "current" : ""}" ${i === at ? 'aria-current="step"' : ""}><span class="flow-dot">${i < at || !next ? "✓" : i + 1}</span>${esc(s.name)}</li>`).join("")}</ol>
        <div class="flow-now">
          <div>
            <strong>${next ? "Now" : "Finished"}: ${esc(stage.name)}</strong>
            <span class="cell-sub">${esc(stage.what)}${next ? ` Done by ${esc(stage.who)}.` : ""}</span>
            ${audit.missing.length
              ? `<ul class="flow-missing">${audit.missing.map((m) => `<li>${esc(m)}</li>`).join("")}</ul>`
              : next ? `<span class="cell-sub text-emerald">Ready to move to ${esc(next.name)}.</span>` : ""}
          </div>
          <div class="page-actions">
            ${(LINKS[audit.stage] || []).map(([route, label]) => `<button class="btn btn-secondary btn-sm" data-go="${route}" data-id="${esc(audit.id)}">${label}</button>`).join("")}
            ${canAudit && next ? `<button class="btn btn-primary btn-sm" data-advance="${esc(audit.id)}" ${audit.missing.length ? "disabled" : ""}>Move to ${esc(next.name)}</button>` : ""}
          </div>
        </div>
      </div>
    </div>`;
}

export async function renderAuditFlow(container, navigate) {
  const data = await apiGet("/api/audit");
  const canAudit = state.user.can_write_auditor_findings;

  container.innerHTML = `
    <div class="page-header">
      <div class="page-title-wrap">
        <div class="page-eyebrow">Audit</div>
        <h1 class="page-title">Process Flow</h1>
        <p class="page-subtitle">Every audit goes through these six stages. It moves on only when the stage is complete.${canAudit ? "" : " Only Internal Audit can plan audits or move them on."}</p>
      </div>
      ${canAudit ? `<div class="page-actions"><button class="btn btn-primary" id="au-plan">Plan an audit</button></div>` : ""}
    </div>

    <ol class="flow-map">${data.stages.map((s, i) => {
      const count = data.engagements.filter((e) => e.stage === s.key).length;
      return `
        <li>
          <div class="flow-map-top"><span class="flow-dot">${i + 1}</span><strong>${esc(s.name)}</strong></div>
          <span class="cell-sub">${esc(s.what)}</span>
          <span class="flow-who">${esc(s.who)}</span>
          <span class="badge ${count ? "badge-blue" : "badge-slate"}">${count} audit${count === 1 ? "" : "s"}</span>
        </li>`;
    }).join("")}</ol>

    ${data.engagements.map((e) => auditCard(e, data.stages, canAudit)).join("")
      || `<div class="card"><div class="card-body muted">No audits have been planned yet.</div></div>`}
  `;

  const done = (message) => {
    toast(message, "success");
    renderAuditFlow(container, navigate);
  };
  byId("au-plan")?.addEventListener("click", () => openPlan(data, null, done));
  container.querySelectorAll("[data-edit]").forEach((btn) =>
    btn.addEventListener("click", () => openPlan(data, data.engagements.find((e) => e.id === btn.dataset.edit), done)));
  container.querySelectorAll("[data-go]").forEach((btn) => btn.addEventListener("click", () => {
    state.auditId = btn.dataset.id;
    navigate(btn.dataset.go);
  }));
  container.querySelectorAll("[data-advance]").forEach((btn) => btn.addEventListener("click", async () => {
    btn.disabled = true;
    try {
      const { stage } = await apiPost(`/api/audit/engagements/${encodeURIComponent(btn.dataset.advance)}/advance`);
      done(`${btn.dataset.advance} moved to ${data.stages.find((s) => s.key === stage).name}.`);
    } catch {
      renderAuditFlow(container, navigate); // The reason is already shown; load the current stage again.
    }
  }));
}

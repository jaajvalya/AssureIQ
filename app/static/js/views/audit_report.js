/** Audit reports: a live draft and issued copies, for executives or for technology leaders. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDate, statusBadge } from "../core/formatters.js";
import { state } from "../core/state.js";
import { RATINGS, byId, formFooter, heatGrid, options, selectField, textArea, wireForm } from "../components/audit_parts.js";
import { openModal } from "../components/modal.js";
import { toast } from "../components/toast.js";

const TREATMENTS = { mitigate: "Reduce", accept: "Accept", transfer: "Transfer", avoid: "Avoid" };
const fullDate = (iso) => new Date(iso).toLocaleString("en-GB", { dateStyle: "long", timeStyle: "short" });
const code = (id) => `<span class="mono text-blue">${esc(id)}</span>`;
const overdue = (yes) => (yes ? ` <span class="badge badge-rose">Overdue</span>` : "");

function section(title, headings, rows, empty) {
  return `
    <section class="report-section"><h2>${esc(title)}</h2>${rows.length
      ? `<div class="table-wrap"><table class="data-table"><thead><tr>${headings.map((h) => `<th>${esc(h)}</th>`).join("")}</tr></thead>
          <tbody>${rows.map((cells) => `<tr>${cells.map((c) => `<td>${c}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`
      : `<p class="muted">${esc(empty)}</p>`}</section>`;
}

const action = (f) => (f.action_plan
  ? `${esc(f.action_plan)}<span class="cell-sub">${esc(f.action_owner)}, due ${fmtDate(f.due_date)}${overdue(f.overdue)}</span>`
  : `<span class="muted">${f.status === "no_action" ? "Not needed" : "None agreed yet"}</span>`);

function executiveBody(r) {
  const problems = r.findings.filter((f) => f.rating !== "satisfactory");
  const strengths = r.findings.filter((f) => f.rating === "satisfactory");
  return [
    section("Decisions needed", ["Decision", "About"], r.decisions.map((d) => [`<strong>${esc(d.text)}</strong>`, `${code(d.id)} ${esc(d.detail)}`]), "No decisions are needed."),
    section("What needs to improve", ["Finding", "Rating", "Agreed action", "Status"],
      problems.map((f) => [`<strong>${esc(f.title)}</strong><span class="cell-sub">${esc(f.id)}${f.platform_area ? ` · ${esc(f.platform_area)}` : ""}</span>`, statusBadge(f.rating), action(f), statusBadge(f.status)]),
      "No findings need improvement."),
    section("What works well", ["Finding", "Area"], strengths.map((f) => [`${code(f.id)} ${esc(f.title)}`, esc(f.platform_area || "–")]), "No satisfactory results have been recorded."),
    section("Risks above appetite", ["Risk", "Score", "Appetite", "Owner", "Response"],
      r.risks.map((k) => [`${code(k.id)} ${esc(k.title)}`, `<strong>${k.residual_score}</strong>`, k.appetite_threshold, esc(k.owner), `<strong>${esc(TREATMENTS[k.treatment])}</strong><span class="cell-sub">${esc(k.preplanned_action)}</span>`]),
      "No open risk is above appetite."),
    section("Open personal data breaches", ["Breach", "Owner", "Authority"],
      r.breaches.map((b) => [`${code(b.id)} ${esc(b.title)}`, esc(b.owner), b.authority_notified_at ? `Notified ${fullDate(b.authority_notified_at)}` : b.authority_deadline ? `Deadline ${fullDate(b.authority_deadline)}` : "–"]),
      "No personal data breaches are open."),
  ].join("");
}

function technologyBody(r) {
  return [
    section("Findings and actions", ["Finding", "Control", "Rating", "Agreed action", "Status"],
      r.findings.map((f) => [
        `${code(f.id)} <strong>${esc(f.title)}</strong><span class="cell-sub">${esc(f.finding_detail)}</span>${f.recommendation ? `<span class="cell-sub"><strong>Recommendation:</strong> ${esc(f.recommendation)}</span>` : ""}`,
        `${code(f.control_id)}<span class="cell-sub">${esc(f.control_title)}</span>`, statusBadge(f.rating), action(f), statusBadge(f.status)]),
      "No findings have been recorded."),
    section("Controls that are not fully effective", ["Control", "Area", "Owner", "Result", "Latest test"],
      r.controls.map((c) => [`${code(c.id)} ${esc(c.title)}`, esc(c.platform_area), esc(c.owner), statusBadge(c.effectiveness), c.tested_at ? `${esc(c.test_summary)}<span class="cell-sub">${fmtDate(c.tested_at)}</span>` : `<span class="muted">No test recorded</span>`]),
      "Every control is effective."),
    section("Open issues", ["Issue", "Area", "Severity", "Owner", "Due", "Plan"],
      r.issues.map((i) => [`${code(i.id)} ${esc(i.title)}`, esc(i.platform_area), statusBadge(i.severity), esc(i.owner), `${fmtDate(i.due_date)}${overdue(i.overdue)}`, esc(i.action_plan)]),
      "No issues are open."),
    section("Measures off target", ["Measure", "Area", "Now", "Target", "Status", "Owner"],
      r.measures.map((m) => [`${code(m.id)} ${esc(m.name)}`, esc(m.platform_area), `<strong>${m.current_value} ${esc(m.unit)}</strong>`, `${m.target_direction === "gte" ? "At least" : "At most"} ${m.interim_target} ${esc(m.unit)}`, statusBadge(m.status), esc(m.owner)]),
      "Every measure is on target."),
    section("Evidence to renew", ["Evidence", "Control", "Collected", "Status", "Owner"],
      r.evidence.map((e) => [`${code(e.id)} ${esc(e.title)}`, code(e.control_id), fmtDate(e.collected_at), statusBadge(e.status), esc(e.owner)]),
      "All evidence is up to date."),
    section(`Changes and requests stopped by policy in the last ${r.gate_days} days`, ["Policy", "Stopped", "Latest"],
      r.gates.map((g) => [`${code(g.id)} ${esc(g.name)}`, g.stopped, fmtDate(g.latest)]), "Nothing was stopped."),
  ].join("");
}

function reportHtml(r) {
  const c = r.counts;
  const e = r.engagement;
  const totals = [
    ["Open findings", `${c.open_findings} of ${c.findings}`], ["Overdue actions", c.overdue_actions],
    ["Effective controls", `${c.effective_controls} of ${c.controls}`], ["Risks above appetite", `${c.risks_above_appetite} of ${c.risks}`],
  ];
  return `
    <article class="card audit-report">
      <header>
        <div class="report-marks">
          <span class="badge ${r.issued ? "badge-emerald" : "badge-amber"}">${r.issued ? `Issued ${esc(r.issued.id)}` : "Draft"}</span>
          ${r.sample_data ? `<span class="badge badge-amber">Sample data</span>` : ""}
          ${r.issued && !r.unchanged ? `<span class="badge badge-rose">Changed after it was issued</span>` : ""}
        </div>
        <h1>${esc(r.title)}</h1>
        <p><strong>For:</strong> ${esc(r.audience)}</p>
        <p><strong>Audit:</strong> ${esc(e.title)} (${esc(e.id)})</p>
        <p><strong>Scope:</strong> ${esc(e.scope)}</p>
        <p><strong>Lead auditor:</strong> ${esc(e.lead_auditor)} · <strong>${r.issued ? `Issued by ${esc(r.issued.issued_by)}` : "Records as of"}</strong> ${fullDate(r.issued?.issued_at ?? r.as_of)}</p>
      </header>
      <section class="report-section">
        <h2>Overall opinion</h2>
        ${r.opinion ? `<p>${statusBadge(r.opinion)}</p><p style="white-space:pre-line;">${esc(r.summary)}</p>` : `<p class="muted">Internal Audit adds its opinion and summary when it issues the report.</p>`}
        <div class="report-totals">${totals.map(([label, value]) => `<div><strong class="tnum">${value}</strong><span>${label}</span></div>`).join("")}</div>
        <p class="muted" style="font-size:12px;">Findings and actions are for this audit. Everything else covers the whole platform.</p>
      </section>
      ${r.kind === "executive" ? executiveBody(r) : technologyBody(r)}
      <section class="report-section"><h2>Heatmap by EDP area</h2>${heatGrid(r.heatmap)}
        <p class="muted" style="font-size:12px;">Each cell shows how many records need attention and takes the colour of the worst one.</p></section>
      ${r.issued ? `<footer class="muted">SHA-256 <span class="mono">${esc(r.issued.sha256)}</span></footer>` : ""}
    </article>`;
}

function openIssue(kind, audit, done) {
  openModal({
    title: "Issue report",
    bodyHtml: `
      <p style="margin:0 0 10px;font-size:13px;">This stores a copy that no longer changes. It isn't emailed: print it or save it as a PDF to send it.</p>
      <div class="form-grid">
        ${selectField("au-opinion", "Overall opinion", [["", "Choose"], ...Object.entries(RATINGS)], "", "full")}
        ${textArea("au-summary", "Summary for the readers")}
      </div>`,
    footerHtml: formFooter("Issue report"),
    onMount: () => wireForm(() => apiPost(`/api/audit/reports/${kind}`, {
      engagement_id: audit.id, opinion: byId("au-opinion").value, summary: byId("au-summary").value,
    }), done),
  });
}

export async function renderAuditReport(container, kind, issuedId = "") {
  const data = await apiGet("/api/audit");
  const audit = data.engagements.find((e) => e.id === state.auditId) ?? data.engagements.find((e) => !["planning", "closed"].includes(e.stage)) ?? data.engagements[0];
  if (!audit) {
    container.innerHTML = `<div class="page-header"><h1 class="page-title">Audit report</h1></div><div class="card"><div class="card-body muted">No audits have been planned yet. Plan one under Process Flow.</div></div>`;
    return;
  }
  const issued = data.reports.filter((r) => r.kind === kind && r.engagement_id === audit.id);
  const report = await apiGet(issuedId ? `/api/audit/issued/${encodeURIComponent(issuedId)}` : `/api/audit/reports/${kind}?engagement=${encodeURIComponent(audit.id)}`);
  const canIssue = state.user.can_write_auditor_findings;
  const atReport = ["reporting", "follow_up"].includes(audit.stage);

  container.innerHTML = `
    <div class="page-header">
      <div class="page-title-wrap">
        <div class="page-eyebrow">Audit</div>
        <h1 class="page-title">${kind === "executive" ? "Executive Report" : "Technology Report"}</h1>
        <p class="page-subtitle">For the ${esc(report.audience)}.${canIssue && !atReport ? " It can be issued while the audit is in the Report or Follow-up stage." : ""}</p>
      </div>
      <div class="page-actions">
        <select class="select" id="ar-audit" aria-label="Audit" style="max-width:260px;">${options(data.engagements.map((e) => [e.id, e.title]), audit.id)}</select>
        <select class="select" id="ar-version" aria-label="Version">${options([["", "Current draft"], ...issued.map((r) => [r.id, `Issued ${fullDate(r.issued_at)}`])], issuedId)}</select>
        <button class="btn btn-secondary" id="ar-print">Print or save as PDF</button>
        ${canIssue ? `<button class="btn btn-primary" id="ar-issue" ${atReport ? "" : "disabled"}>Issue report</button>` : ""}
      </div>
    </div>
    ${reportHtml(report)}
  `;
  byId("ar-audit").addEventListener("change", (e) => {
    state.auditId = e.target.value;
    renderAuditReport(container, kind);
  });
  byId("ar-version").addEventListener("change", (e) => renderAuditReport(container, kind, e.target.value));
  byId("ar-print").addEventListener("click", () => window.print());
  byId("ar-issue")?.addEventListener("click", () => openIssue(kind, audit, ({ id }) => {
    toast(`${id} issued.`, "success");
    renderAuditReport(container, kind, id);
  }));
}

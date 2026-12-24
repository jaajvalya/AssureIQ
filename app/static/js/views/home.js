/** Home, titled Executive Posture: what leaders need to see across Governance, Risk, Compliance and Audit. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDate, fmtDateTime, statusBadge } from "../core/formatters.js";
import { state } from "../core/state.js";
import { heatGrid } from "../components/audit_parts.js";
import { renderMaturityBarChart, renderMiniRing, renderMultiDonut, renderSparkline } from "../components/charts.js";
import { ICONS } from "../components/icons.js";
import { riskMatrix } from "../components/risk_matrix.js";
import { toast } from "../components/toast.js";

const GREEN = "#059669", AMBER = "#D97706", RED = "#DC2626", BLUE = "#2563EB", GREY = "#94A3B8";

const READINESS = [
  ["on_track", "On track", GREEN, "badge-emerald"],
  ["watch", "Watch", AMBER, "badge-amber"],
  ["at_risk", "At risk", RED, "badge-rose"],
  ["gap", "No control", GREY, "badge-slate"],
];
const DOMAIN_STATUS = { certified: ["badge-emerald", "Certified"], provisional: ["badge-amber", "Provisional"], at_risk: ["badge-rose", "At risk"] };
const FINDING_STATUS = [
  ["awaiting_response", "Needs an action", RED],
  ["in_progress", "Action under way", AMBER],
  ["ready_to_check", "Ready to check", BLUE],
  ["done", "Closed or no action", GREEN],
];

const percent = (part, whole) => (whole ? Math.round((part / whole) * 100) : 0);
const count = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;
const badge = (tone, text) => `<span class="badge ${tone}">${esc(text)}</span>`;
const empty = (text) => `<p class="muted ov-empty">${esc(text)}</p>`;

function countdown(deadline) {
  const seconds = Math.floor((new Date(deadline).getTime() - Date.now()) / 1000);
  if (seconds <= 0) return "OVERDUE";
  const two = (n) => String(Math.floor(n)).padStart(2, "0");
  return `${two(seconds / 3600)}h ${two((seconds % 3600) / 60)}m ${two(seconds % 60)}s`;
}

/** Parts are [label, value, colour]. */
const legend = (parts) => `
  <div class="legend-stack">${parts.map(([label, value, color]) => `
    <div class="legend-row"><span><i class="legend-dot" style="background:${color};"></i>${esc(label)}</span><strong class="tnum">${value}</strong></div>`).join("")}
  </div>`;

function stackedBar(parts) {
  const total = parts.reduce((sum, [, value]) => sum + value, 0);
  return `<div class="stacked-bar">${parts.filter(([, value]) => value).map(([label, value, color]) =>
    `<span style="width:${(value / total) * 100}%;background:${color};" title="${esc(label)}: ${value}"></span>`).join("")}</div>`;
}

const donut = (parts, center, label) => `
  <div class="ov-donut">
    ${renderMultiDonut(parts.map(([name, value, color]) => ({ label: name, value, color })), center, label, 124)}
    ${legend(parts)}
  </div>`;

const card = (title, desc, route, body, cls = "") => `
  <div class="card ${cls}">
    <div class="card-header">
      <div><h3 class="card-title">${esc(title)}</h3><p class="card-desc">${esc(desc)}</p></div>
      <button class="btn btn-secondary btn-xs" data-nav="${route}" aria-label="Open ${esc(title)}">Open</button>
    </div>
    <div class="card-body">${body}</div>
  </div>`;

/** A row with a title, a smaller line below it and something on the right. */
const row = (title, sub, right) => `
  <li><div><span class="ov-row-title">${esc(title)}</span><span class="ov-row-sub">${esc(sub)}</span></div>${right}</li>`;
const rows = (items, none) => (items.length ? `<ul class="ov-rows">${items.join("")}</ul>` : empty(none));

const section = (key, icon, title, summary, body) => `
  <section class="ov-section" id="ov-${key}" aria-labelledby="ov-${key}-title">
    <div class="ov-heading">
      <span class="ov-icon">${ICONS[icon]}</span>
      <h2 id="ov-${key}-title">${title}</h2>
      <p>${esc(summary)}</p>
    </div>
    ${body}
  </section>`;

const pillar = (key, label, value, whole, foot, tone, note, ringPct, ringColor) => `
  <button class="kpi-card kpi-interactive" data-jump="ov-${key}">
    <div class="kpi-top"><span class="ov-pillar">${label}</span>${badge(tone, note)}</div>
    <div class="home-kpi-body">
      <div>
        <div class="kpi-value">${value}<span class="home-kpi-denom"> of ${whole}</span></div>
        <div class="kpi-foot">${esc(foot)}</div>
      </div>
      ${renderMiniRing(ringPct, ringColor, 44)}
    </div>
  </button>`;

function breachBanner(breach) {
  if (!breach) return "";
  const records = breach.affected_records_est ? ` · About ${breach.affected_records_est.toLocaleString()} records` : "";
  return `
    <div class="breach-banner" style="margin-bottom:10px;">
      <div>
        <div style="display:flex;align-items:center;gap:8px;margin-bottom:3px;">
          ${badge("badge-rose", "72-hour breach clock running")}<span class="mono muted">${esc(breach.id)}</span>
        </div>
        <div style="font-weight:700;font-size:14px;color:var(--ink-900);">${esc(breach.title)}</div>
        <div class="muted" style="font-size:12px;">Owner: ${esc(breach.owner)}${records} · Known since ${fmtDateTime(breach.awareness_time)}</div>
      </div>
      <div style="display:flex;align-items:center;gap:14px;">
        <div class="clock-digits" id="ov-clock" data-deadline="${esc(breach.authority_deadline)}">${countdown(breach.authority_deadline)}</div>
        <button class="btn btn-danger-soft btn-sm" data-nav="incidents">Open incident</button>
      </div>
    </div>`;
}

function attention(queue) {
  const tones = { critical: ["aq-critical", "badge-rose"], high: ["aq-high", "badge-amber"], warning: ["aq-warning", "badge-amber"] };
  return `
    <div class="card" style="margin-bottom:10px;">
      <div class="card-header">
        <div><h2 class="card-title">Needs attention</h2><p class="card-desc">Most urgent first</p></div>
        ${badge(queue.length ? "badge-rose" : "badge-emerald", String(queue.length))}
      </div>
      <div class="card-body">${queue.length ? `<div class="grid-3">${queue.map((item) => {
        const [edge, tone] = tones[item.severity] || ["aq-info", "badge-blue"];
        return `
          <button class="action-queue-item ${edge}" data-nav="${esc(item.route)}">
            ${badge(tone, item.tag)}
            <div class="aq-title" style="margin-top:4px;">${esc(item.title)}</div>
            <div class="aq-detail">${esc(item.detail)}</div>
          </button>`;
      }).join("")}</div>` : empty("Nothing needs attention.")}</div>
    </div>`;
}

function governanceSection(gov, maturity) {
  const domains = gov.domains.map((d) => row(
    d.domain_name, `Owner: ${d.data_owner} · Steward: ${d.data_steward}`,
    badge(...(DOMAIN_STATUS[d.certification_status] || ["badge-slate", d.certification_status]))));
  const below = maturity.filter((m) => m.current_tier < m.target_tier).length;
  return section("governance", "landmark", "Governance", "Who owns the data, how mature it is and what the councils decided", `
    <div class="grid-3">
      ${card("Business domains", "Ownership and certification", "gov-domains", rows(domains, "No domains have been added yet."))}
      ${card("Maturity by EDP area", "Current tier against target tier", "assurance", maturity.length ? `
        ${renderMaturityBarChart(maturity)}
        <div class="ov-key">
          <span><i class="legend-dot" style="background:${GREEN};"></i>At target</span>
          <span><i class="legend-dot" style="background:${BLUE};"></i>Below target</span>
          <span><i class="legend-dot" style="background:#DBEAFE;border:1px solid #93C5FD;"></i>Target</span>
          ${badge(below ? "badge-amber" : "badge-emerald", `${below} below target`)}
        </div>` : empty("No maturity assessments have been recorded yet."))}
      ${card("Council decisions", "Awaiting a decision first, then the latest", "gov-councils", `
        ${rows(gov.decisions.map((d) => row(d.title, `${d.owner} · ${fmtDate(d.effective_date)}`, statusBadge(d.status === "in_review" ? "pending" : d.status))), "No decisions have been recorded yet.")}
        ${gov.meetings.length ? `<h4 class="ov-subhead">Next meetings</h4>
          <div class="ov-meetings">${gov.meetings.map((m) => `<span>${esc(m.name)}</span><strong>${fmtDate(m.next_session_at)}</strong>`).join("")}</div>` : ""}`)}
    </div>`);
}

function riskSection(data) {
  const { top_risks: risks, risk_summary: rs, issues_breakdown: ib, kpis: k } = data;
  const bars = risks.slice(0, 6).map((r) => {
    const over = r.residual_score > r.appetite_threshold;
    return `
      <div class="ov-risk">
        <div><span class="ov-row-title">${esc(r.title)}</span><strong class="tnum" style="color:${over ? "var(--rose-700)" : "var(--ink-700)"};">${r.residual_score} / ${r.appetite_threshold}</strong></div>
        <div class="edp-bar-track">
          <div class="edp-bar-target" style="left:${percent(r.appetite_threshold, 25)}%;" title="Appetite ${r.appetite_threshold}"></div>
          <div class="edp-bar-fill" style="width:${percent(r.residual_score, 25)}%;background:${over ? RED : BLUE};"></div>
        </div>
      </div>`;
  }).join("");
  const severity = [["Critical", ib.by_severity.critical, RED], ["High", ib.by_severity.high, AMBER], ["Medium", ib.by_severity.medium, BLUE], ["Low", ib.by_severity.low, GREY]];
  const tile = (tone, n, label) => `<div class="rag-tile rag-${tone}"><span class="rag-num tnum">${n}</span><span class="rag-lbl">${label}</span></div>`;
  return section("risk", "alert", "Risk", "Where Rheem is exposed and whether it is within appetite", `
    <div class="grid-3">
      ${card("Risk map", "Open risks by likelihood and impact, after controls", "risks", risks.length ? riskMatrix(risks) : empty("No open risks."))}
      ${card("Top risks against appetite", "Score out of 25. The dark line marks the appetite.", "risks", bars || empty("No open risks."))}
      ${card("Indicators and issues", "Early warnings and work still to do", "issues", `
        <h4 class="ov-subhead" style="margin-top:0;">Key risk indicators</h4>
        <div class="rag-pill-row">${tile("red", rs.red, "Red")}${tile("amber", rs.yellow, "Amber")}${tile("emerald", rs.green, "Green")}</div>
        <h4 class="ov-subhead">Open issues</h4>
        ${stackedBar(severity)}
        <div style="margin-top:8px;">${legend([...severity, ["Overdue", ib.overdue, "#7F1D1D"]])}</div>
        <h4 class="ov-subhead">Exceptions</h4>
        ${legend([["Approved and in use", k.active_waivers, BLUE], ["Waiting for approval", k.pending_waivers, AMBER]])}`)}
    </div>`);
}

function complianceSection(data, obligations) {
  const { controls_breakdown: cb, gate_summary: gates, measures_snapshot: measures, kpis: k } = data;
  const readiness = READINESS.map(([key, label, color]) => [label, obligations.filter((o) => o.readiness === key).length, color]);
  const worst = obligations.filter((o) => o.readiness !== "on_track").slice(0, 6).map((o) => {
    const [, label, , tone] = READINESS.find(([key]) => key === o.readiness);
    return row(o.title, `${o.id} · ${o.owner}`, badge(tone, label));
  });
  const automation = [["Automated", cb.by_automation.automated, "#1D4ED8"], ["Partly automated", cb.by_automation.semi_automated, "#60A5FA"], ["Manual", cb.by_automation.manual, GREY]];
  const outcomes = [["Allowed", gates.allow, GREEN], ["Warned", gates.warn, AMBER], ["Quarantined", gates.quarantine, "#7C3AED"], ["Blocked", gates.block, RED], ["Emergency access", gates.break_glass, "#0F172A"]].filter(([, n]) => n);
  return section("compliance", "shield", "Compliance", "Whether controls meet product, safety, privacy and environmental obligations", `
    <div class="grid-3">
      ${card("Obligation readiness", "Each obligation takes the state of its weakest control", "obligations", obligations.length ? `
        ${stackedBar(readiness)}
        <div class="ov-key" style="margin:8px 0;">${readiness.map(([label, n, color]) => `<span><i class="legend-dot" style="background:${color};"></i>${label} <strong>${n}</strong></span>`).join("")}</div>
        ${rows(worst, "Every obligation is on track.")}` : empty("No obligations have been added yet."))}
      ${card("Control health", "Results of the latest control tests", "controls", `
        ${donut([["Effective", cb.effective, GREEN], ["Partly effective", cb.partially_effective, AMBER], ["Deficient", cb.deficient, RED], ["Not tested", cb.not_tested, GREY]], `${Math.round(k.control_effectiveness_pct)}%`, "Effective")}
        <h4 class="ov-subhead">How controls run</h4>
        ${stackedBar(automation)}
        <div style="margin-top:8px;">${legend(automation)}</div>
        <h4 class="ov-subhead">Policy checks</h4>
        ${gates.total ? `${stackedBar(outcomes)}<div class="ov-key">${outcomes.map(([label, n, color]) => `<span><i class="legend-dot" style="background:${color};"></i>${label} <strong>${n}</strong></span>`).join("")}</div>` : empty("No policy checks yet.")}`)}
      ${card("Compliance measures", `${k.measures_on_target} of ${k.measures_total} on target`, "monitoring", rows(measures.map((m) => row(
        m.name, `${m.current_value} ${m.unit} · Target ${m.target_direction === "lte" ? "at most" : "at least"} ${m.final_target} ${m.unit}`,
        renderSparkline(m.history, m.status))), "No measures have been added yet."))}
    </div>`);
}

function auditSection(data, audit, canReport) {
  const { stages, engagements, findings, heatmap } = audit;
  const { evidence_breakdown: ev, chain_status: chain, board_reports: reports } = data;
  const finished = (f) => ["closed", "no_action"].includes(f.status);
  const byStatus = FINDING_STATUS.map(([key, label, color]) => [label, findings.filter((f) => (key === "done" ? finished(f) : f.status === key)).length, color]);
  const open = findings.filter((f) => !finished(f));
  const audits = engagements.map((e) => {
    const now = stages.findIndex((s) => s.key === e.stage);
    return `
      <li class="ov-audit">
        <span class="ov-row-title">${esc(e.title)}</span>
        <div class="ov-stages" role="img" aria-label="Stage ${now + 1} of ${stages.length}: ${esc(stages[now].name)}">${stages.map((_, i) => `<i class="${i < now || e.stage === "closed" ? "done" : i === now ? "current" : ""}"></i>`).join("")}</div>
        <span class="ov-row-sub"><strong>${esc(stages[now].name)}</strong> · ${e.ends_on ? `Ends ${fmtDate(e.ends_on)} · ` : ""}${count(e.open_findings, "open finding")}</span>
      </li>`;
  });
  return section("audit", "award", "Audit", "Independent checks, open findings and whether the proof holds up", `
    <div class="grid-3" style="margin-bottom:10px;">
      ${card("Audit programme", "How far each audit has got", "audit-flow", rows(audits, "No audits have been planned yet."))}
      ${card("Audit findings", `${open.length} still open`, "audit-findings", findings.length ? `
        ${donut(byStatus, String(open.length), "Open")}
        ${rows(open.slice(0, 4).map((f) => row(f.title, f.action_owner ? `${f.action_owner} · Due ${fmtDate(f.due_date)}` : "No action agreed yet",
          f.overdue ? badge("badge-rose", "Overdue") : statusBadge(f.status))), "Every finding is closed.")}` : empty("No findings have been recorded yet."))}
      ${card("Evidence and board reports", "Proof behind the figures on this page", "evidence", `
        ${legend([["Up-to-date evidence", ev.valid, GREEN], ["Out-of-date evidence", ev.stale, AMBER], ["Altered evidence", ev.tampered, RED]])}
        <h4 class="ov-subhead">Audit trail</h4>
        ${badge(chain.verified ? "badge-emerald" : "badge-rose", chain.verified ? `Verified, ${count(chain.total_entries, "entry", "entries")}` : "Entries have been altered")}
        <h4 class="ov-subhead">Board reports</h4>
        ${rows(reports.slice(0, 3).map((r) => row(r.title, `${r.generated_by} · ${fmtDate(r.generated_at)}`, "")), "No board reports yet.")}
        ${canReport ? `<button class="btn btn-primary btn-sm" id="ov-board" style="margin-top:8px;">Generate board report</button>` : ""}`)}
    </div>
    ${card("Heatmap by EDP area", "Each cell takes the colour of its worst record and shows how many need attention", "audit-heatmap", heatGrid(heatmap))}`);
}

export async function renderHome(container, navigate) {
  const [data, overview] = await Promise.all([apiGet("/api/dashboard"), apiGet("/api/overview")]);
  state.dashboardCache = data;
  const { kpis: k, risk_summary: rs, overall_status: status } = data;
  const { governance, compliance, audit } = overview;
  const breach = data.active_breaches[0];

  const certified = governance.domains.filter((d) => d.certification_status === "certified").length;
  const domainsAtRisk = governance.domains.filter((d) => d.certification_status === "at_risk").length;
  const within = rs.total - rs.over_appetite;
  const onTrack = compliance.obligations.filter((o) => o.readiness === "on_track").length;
  const atRisk = compliance.obligations.filter((o) => ["at_risk", "gap"].includes(o.readiness)).length;
  const settled = audit.findings.length - k.open_audit_findings;
  const active = audit.engagements.filter((e) => !["planning", "closed"].includes(e.stage)).length;
  const tone = (bad) => (bad ? "badge-rose" : "badge-emerald");
  const ring = (part, whole) => [percent(part, whole), part === whole ? GREEN : percent(part, whole) >= 75 ? BLUE : AMBER];

  container.innerHTML = `
    <div class="home-hero-bar">
      <div>
        <div class="home-hero-eyebrow">
          <span class="home-status-pill status-hero-${esc(status.level)}">${esc(status.label)}</span>
          <span class="muted" style="font-size:11.5px;">Water heaters · HVAC · Connected products</span>
        </div>
        <h1 class="page-title" style="margin-top:4px;">Executive Posture</h1>
        <p class="page-subtitle">${esc(status.summary)}</p>
      </div>
    </div>

    ${breachBanner(breach)}

    <div class="grid-4" style="margin-bottom:10px;">
      ${pillar("governance", "Governance", certified, governance.domains.length, "domains certified", tone(domainsAtRisk), `${domainsAtRisk} at risk`, ...ring(certified, governance.domains.length))}
      ${pillar("risk", "Risk", within, rs.total, "risks within appetite", tone(rs.over_appetite), `${rs.over_appetite} above appetite`, ...ring(within, rs.total))}
      ${pillar("compliance", "Compliance", onTrack, compliance.obligations.length, "obligations on track", tone(atRisk), `${atRisk} at risk or uncovered`, ...ring(onTrack, compliance.obligations.length))}
      ${pillar("audit", "Audit", settled, audit.findings.length, "findings settled", tone(k.open_audit_findings), `${k.open_audit_findings} open · ${count(active, "audit")} under way`, ...ring(settled, audit.findings.length))}
    </div>

    ${attention(data.action_queue)}
    ${governanceSection(governance, data.maturity)}
    ${riskSection(data)}
    ${complianceSection(data, compliance.obligations)}
    ${auditSection(data, audit, !state.user.readonly_management)}
  `;

  const clock = document.getElementById("ov-clock");
  if (clock) {
    const timer = setInterval(() => {
      if (document.body.contains(clock)) clock.textContent = countdown(clock.dataset.deadline);
      else clearInterval(timer);
    }, 1000);
  }
  container.querySelectorAll("[data-nav]").forEach((el) => el.addEventListener("click", () => navigate(el.dataset.nav)));
  container.querySelectorAll("[data-jump]").forEach((el) => el.addEventListener("click", () =>
    document.getElementById(el.dataset.jump).scrollIntoView({ behavior: "smooth", block: "start" })));
  document.getElementById("ov-board")?.addEventListener("click", async (event) => {
    event.target.disabled = true;
    try {
      const report = await apiPost("/api/reports/board", {});
      toast(`${report.title} was saved.`, "success");
      renderHome(container, navigate);
    } catch {
      event.target.disabled = false; // The reason is already shown as a message.
    }
  });
}

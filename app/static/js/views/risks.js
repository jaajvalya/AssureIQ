/** M10 Risk Register: add, rate, review and close risks. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDate, fmtDateTime, statusBadge } from "../core/formatters.js";
import { state } from "../core/state.js";
import { closeModal, openModal } from "../components/modal.js";
import { toast } from "../components/toast.js";

const LIKELIHOOD = ["Rare", "Unlikely", "Possible", "Likely", "Almost certain"];
const IMPACT = ["Minor", "Moderate", "Serious", "Major", "Severe"];
const TREATMENTS = { mitigate: "Reduce", accept: "Accept", transfer: "Transfer", avoid: "Avoid" };
const EVENTS = { added: "Added", changed: "Changed", reviewed: "Reviewed", closed: "Closed", reopened: "Reopened" };
const AREAS = ["A01", "A02", "A03", "A04", "A05", "A06", "A07", "A08", "A09", "A10"];
const REVIEW_DAYS = 90;

const byId = (id) => document.getElementById(id);
const scoreTone = (score) => (score >= 15 ? "rose" : score >= 8 ? "amber" : "emerald");
const inDays = (days) => new Date(Date.now() + days * 86400000).toISOString().slice(0, 10);

const options = (entries, selected) =>
  entries.map(([value, label]) => `<option value="${esc(value)}" ${String(value) === String(selected ?? "") ? "selected" : ""}>${esc(label)}</option>`).join("");

function ratingField(id, label, names, selected) {
  const entries = [["", "Choose"], ...names.map((name, i) => [i + 1, `${i + 1} – ${name}`])];
  return `<div class="form-field"><label for="${id}">${label}</label><select class="select" id="${id}">${options(entries, selected)}</select></div>`;
}

function textField(id, label, value, attrs = "") {
  return `<div class="form-field"><label for="${id}">${label}</label><input class="input" id="${id}" value="${esc(value ?? "")}" ${attrs} /></div>`;
}

function heatMap(open) {
  const cell = (likelihood, impact) => {
    const risks = open.filter((r) => r.residual_likelihood === likelihood && r.residual_impact === impact);
    const tone = scoreTone(likelihood * impact);
    return `<td style="border:2px solid #FFFFFF;height:38px;text-align:center;background:var(--${tone}-50);color:var(--${tone}-700);">
      ${risks.length ? `<span title="${esc(risks.map((r) => `${r.id} ${r.title}`).join("\n"))}" style="font-weight:700;font-size:15px;">${risks.length}</span>` : ""}
    </td>`;
  };
  const unrated = open.filter((r) => !r.residual_likelihood).length;
  return `
    <table style="width:100%;border-collapse:collapse;table-layout:fixed;font-size:11px;">
      <tbody>
        ${[5, 4, 3, 2, 1].map((l) => `<tr><th style="width:96px;text-align:right;padding-right:8px;font-weight:500;" class="muted">${LIKELIHOOD[l - 1]}</th>${[1, 2, 3, 4, 5].map((i) => cell(l, i)).join("")}</tr>`).join("")}
        <tr><td></td>${IMPACT.map((name) => `<td class="muted" style="text-align:center;padding-top:4px;">${name}</td>`).join("")}</tr>
      </tbody>
    </table>
    ${unrated ? `<div class="muted" style="font-size:12px;margin-top:6px;">${unrated} not shown: likelihood and impact aren't rated yet.</div>` : ""}
  `;
}

function riskRow(r, canEdit) {
  const id = esc(r.id);
  const open = r.status === "open";
  return `
    <tr>
      <td style="max-width:280px;">
        <span class="mono text-blue" style="font-weight:700;">${id}</span>
        <span class="cell-title">${esc(r.title)}</span>
        <span class="cell-sub">${esc(r.category)}${r.platform_area ? ` · ${esc(r.platform_area)}` : ""}</span>
        ${r.control_ids.length ? `<span class="cell-sub mono">${esc(r.control_ids.join(", "))}</span>` : `<span class="cell-sub text-amber">No controls linked</span>`}
      </td>
      <td>${esc(r.owner)}</td>
      <td class="tnum" style="white-space:nowrap;">
        ${r.inherent_score} → <span class="badge badge-${scoreTone(r.residual_score)}">${r.residual_score}</span>
        <span class="cell-sub ${open && r.over_appetite ? "text-rose" : ""}">${r.over_appetite ? "Above" : "Within"} appetite of ${r.appetite_threshold}</span>
      </td>
      <td style="max-width:260px;font-size:12.5px;"><strong>${esc(TREATMENTS[r.treatment])}</strong><span class="cell-sub">${esc(r.preplanned_action)}</span></td>
      <td>${r.kri_name
        ? `${statusBadge(r.kri_status)}<span class="cell-sub">${esc(r.kri_name)}: <strong class="tnum">${r.kri_current} ${esc(r.kri_unit)}</strong></span>`
        : `<span class="muted">None</span>`}</td>
      <td style="white-space:nowrap;">
        ${open
          ? `${r.next_review_date ? fmtDate(r.next_review_date) : "Not set"}${r.review_overdue ? `<div><span class="badge badge-rose">Overdue</span></div>` : ""}`
          : `${statusBadge("closed")}<span class="cell-sub" style="white-space:normal;">${esc(r.closure_reason)}</span>`}
      </td>
      <td>
        <div style="display:flex;flex-wrap:wrap;gap:5px;width:122px;">
          ${canEdit && open ? `
            <button class="btn btn-primary btn-xs" data-act="review" data-id="${id}">Review</button>
            <button class="btn btn-secondary btn-xs" data-act="edit" data-id="${id}">Edit</button>` : ""}
          <button class="btn btn-secondary btn-xs" data-act="history" data-id="${id}">History</button>
          ${canEdit ? `<button class="btn btn-secondary btn-xs" data-act="${open ? "close" : "reopen"}" data-id="${id}">${open ? "Close" : "Reopen"}</button>` : ""}
        </div>
      </td>
    </tr>
  `;
}

/** Wire the modal buttons; the form stays open when the server refuses the change. */
function wireForm(send, done) {
  byId("rk-cancel").onclick = closeModal;
  byId("rk-save").onclick = async () => {
    const save = byId("rk-save");
    save.disabled = true;
    try {
      await send();
      closeModal();
      done();
    } catch {
      save.disabled = false; // The reason is already shown as a message.
    }
  };
}

const footer = (label) => `<button class="btn btn-secondary" id="rk-cancel">Cancel</button><button class="btn btn-primary" id="rk-save">${label}</button>`;

function showScore(target, likelihoodId, impactId) {
  const update = () => {
    const score = Number(byId(likelihoodId).value) * Number(byId(impactId).value);
    byId(target).innerHTML = score ? `<span class="badge badge-${scoreTone(score)}">Score ${score} of 25</span>` : "";
  };
  byId(likelihoodId).addEventListener("change", update);
  byId(impactId).addEventListener("change", update);
  update();
}

function openRiskForm(data, r, done) {
  const categories = [...new Set(data.risks.map((x) => x.category))].sort();
  const linked = new Set(r?.control_ids || []);
  openModal({
    title: r ? `Edit ${r.id}` : "Add risk",
    bodyHtml: `
      <div class="form-grid">
        <div class="form-field full"><label for="rk-title">Risk</label><input class="input" id="rk-title" value="${esc(r?.title ?? "")}" placeholder="What could go wrong?" /></div>
        <div class="form-field full"><label for="rk-desc">Cause and effect (optional)</label><textarea class="textarea" id="rk-desc" style="min-height:52px;">${esc(r?.description ?? "")}</textarea></div>
        ${textField("rk-category", "Category", r?.category, 'list="rk-categories"')}
        ${textField("rk-owner", "Owner", r?.owner ?? state.user.name, 'list="rk-owners"')}
        <datalist id="rk-categories">${categories.map((c) => `<option value="${esc(c)}"></option>`).join("")}</datalist>
        <datalist id="rk-owners">${data.owners.map((o) => `<option value="${esc(o)}"></option>`).join("")}</datalist>

        <div class="form-field full" style="flex-direction:row;gap:8px;align-items:center;margin-top:4px;"><strong>Without controls</strong><span id="rk-inherent"></span></div>
        ${ratingField("rk-il", "Likelihood", LIKELIHOOD, r?.inherent_likelihood)}
        ${ratingField("rk-ii", "Impact", IMPACT, r?.inherent_impact)}
        <div class="form-field full" style="flex-direction:row;gap:8px;align-items:center;margin-top:4px;"><strong>With today's controls</strong><span id="rk-residual"></span></div>
        ${ratingField("rk-rl", "Likelihood", LIKELIHOOD, r?.residual_likelihood)}
        ${ratingField("rk-ri", "Impact", IMPACT, r?.residual_impact)}

        ${textField("rk-appetite", "Highest acceptable score (1–25)", r?.appetite_threshold ?? data.default_appetite, 'type="number" min="1" max="25"')}
        <div class="form-field"><label for="rk-treatment">Response</label><select class="select" id="rk-treatment">${options(Object.entries(TREATMENTS), r?.treatment ?? "mitigate")}</select></div>
        <div class="form-field full"><label for="rk-plan">Response plan</label><textarea class="textarea" id="rk-plan" style="min-height:52px;">${esc(r?.preplanned_action ?? "")}</textarea></div>
        ${textField("rk-next", "Next review", r?.next_review_date ?? inDays(REVIEW_DAYS), 'type="date"')}
        <div class="form-field"><label for="rk-area">EDP area (optional)</label><select class="select" id="rk-area">${options([["", "None"], ...AREAS.map((a) => [a, a])], r?.platform_area)}</select></div>
        <div class="form-field full"><label>Controls that reduce this risk</label>
          <div style="max-height:116px;overflow-y:auto;border:1px solid var(--border);border-radius:6px;padding:6px 8px;">
            ${data.controls.map((c) => `<label style="display:flex;gap:7px;align-items:baseline;font-weight:400;padding:2px 0;"><input type="checkbox" name="rk-control" value="${esc(c.id)}" ${linked.has(c.id) ? "checked" : ""} /><span><span class="mono">${esc(c.id)}</span> ${esc(c.title)}</span></label>`).join("")
              || `<span class="muted" style="font-size:12px;">No controls have been added yet.</span>`}
          </div></div>

        <div class="form-field full" style="margin-top:4px;"><strong>Key risk indicator (optional)</strong>
          <span class="cell-sub">A number to watch. If lower readings are better, make the amber limit higher than the green limit. If higher readings are better, make it lower.</span></div>
        ${textField("rk-kri", "What is measured", r?.kri_name)}
        ${textField("rk-unit", "Unit", r?.kri_unit)}
        ${textField("rk-current", "Current reading", r?.kri_current, 'type="number" step="any"')}
        <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;">
          ${textField("rk-green", "Green limit", r?.kri_green_max, 'type="number" step="any"')}
          ${textField("rk-amber", "Amber limit", r?.kri_yellow_max, 'type="number" step="any"')}
        </div>
      </div>
    `,
    footerHtml: footer(r ? "Save" : "Add risk"),
    onMount: (card) => {
      showScore("rk-inherent", "rk-il", "rk-ii");
      showScore("rk-residual", "rk-rl", "rk-ri");
      wireForm(() => apiPost(r ? `/api/risks/${encodeURIComponent(r.id)}/update` : "/api/risks", {
        title: byId("rk-title").value,
        description: byId("rk-desc").value,
        category: byId("rk-category").value,
        owner: byId("rk-owner").value,
        inherent_likelihood: byId("rk-il").value,
        inherent_impact: byId("rk-ii").value,
        residual_likelihood: byId("rk-rl").value,
        residual_impact: byId("rk-ri").value,
        appetite_threshold: byId("rk-appetite").value,
        treatment: byId("rk-treatment").value,
        preplanned_action: byId("rk-plan").value,
        next_review_date: byId("rk-next").value,
        platform_area: byId("rk-area").value,
        control_ids: [...card.querySelectorAll('[name="rk-control"]:checked')].map((box) => box.value),
        kri_name: byId("rk-kri").value,
        kri_unit: byId("rk-unit").value,
        kri_current: byId("rk-current").value,
        kri_green_max: byId("rk-green").value,
        kri_yellow_max: byId("rk-amber").value,
      }), () => done(r ? `${r.id} saved.` : "Risk added."));
    },
  });
}

function openReview(r, done) {
  openModal({
    title: `Review ${r.id}`,
    bodyHtml: `
      <p style="margin:0 0 10px;font-size:13px;"><strong>${esc(r.title)}</strong></p>
      <div class="form-grid">
        <div class="form-field full" style="flex-direction:row;gap:8px;align-items:center;"><strong>With today's controls</strong><span id="rk-residual"></span></div>
        ${ratingField("rk-rl", "Likelihood", LIKELIHOOD, r.residual_likelihood)}
        ${ratingField("rk-ri", "Impact", IMPACT, r.residual_impact)}
        ${r.kri_name ? textField("rk-current", `${esc(r.kri_name)}${r.kri_unit ? ` (${esc(r.kri_unit)})` : ""}`, r.kri_current, 'type="number" step="any"') : ""}
        ${textField("rk-next", "Next review", inDays(REVIEW_DAYS), 'type="date"')}
        <div class="form-field full"><label for="rk-note">What did you find?</label><textarea class="textarea" id="rk-note"></textarea></div>
      </div>
    `,
    footerHtml: footer("Save review"),
    onMount: () => {
      showScore("rk-residual", "rk-rl", "rk-ri");
      wireForm(() => apiPost(`/api/risks/${encodeURIComponent(r.id)}/review`, {
        residual_likelihood: byId("rk-rl").value,
        residual_impact: byId("rk-ri").value,
        next_review_date: byId("rk-next").value,
        note: byId("rk-note").value,
        ...(r.kri_name ? { kri_current: byId("rk-current").value } : {}),
      }), () => done(`Review of ${r.id} saved.`));
    },
  });
}

function openReason(r, action, done) {
  const closing = action === "close";
  openModal({
    title: `${closing ? "Close" : "Reopen"} ${r.id}`,
    bodyHtml: `
      <p style="margin:0 0 10px;font-size:13px;"><strong>${esc(r.title)}</strong></p>
      <div class="form-field"><label for="rk-reason">Reason</label><textarea class="textarea" id="rk-reason"></textarea>
        ${closing ? `<span class="cell-sub">The risk and its history are kept, and it can be reopened.</span>` : ""}</div>
    `,
    footerHtml: footer(closing ? "Close risk" : "Reopen risk"),
    onMount: () => wireForm(
      () => apiPost(`/api/risks/${encodeURIComponent(r.id)}/${action}`, { reason: byId("rk-reason").value }),
      () => done(`${r.id} ${closing ? "closed" : "reopened"}.`)
    ),
  });
}

async function openHistory(r) {
  const { history } = await apiGet(`/api/risks/${encodeURIComponent(r.id)}/history`);
  openModal({
    title: `History of ${r.id}`,
    bodyHtml: `
      <p style="margin:0 0 10px;font-size:13px;"><strong>${esc(r.title)}</strong>${r.description ? `<br />${esc(r.description)}` : ""}</p>
      <div class="table-wrap"><table class="data-table">
        <thead><tr><th>When</th><th>What</th><th>Score</th><th>Indicator</th></tr></thead>
        <tbody>${history.map((h) => `
          <tr>
            <td style="white-space:nowrap;">${fmtDateTime(h.recorded_at)}<span class="cell-sub">${esc(h.actor)}</span></td>
            <td>${esc(EVENTS[h.event])}${h.note ? `<span class="cell-sub" style="overflow-wrap:anywhere;">${esc(h.note)}</span>` : ""}</td>
            <td class="tnum">${h.residual_score}<span class="cell-sub">Appetite ${h.appetite_threshold}</span></td>
            <td>${h.kri_status ? `${statusBadge(h.kri_status)}<span class="cell-sub tnum">${h.kri_current}</span>` : "—"}</td>
          </tr>`).join("") || `<tr><td colspan="4" class="muted">No changes recorded yet.</td></tr>`}</tbody>
      </table></div>
    `,
  });
}

export async function renderRisks(container) {
  const data = await apiGet("/api/risks");
  const canEdit = !state.user.readonly_management;
  const open = data.risks.filter((r) => r.status === "open");
  const stats = [
    ["Open risks", open.length, null],
    ["Above appetite", open.filter((r) => r.over_appetite).length, "rose"],
    ["Red indicators", open.filter((r) => r.kri_status === "red").length, "rose"],
    ["Reviews overdue", open.filter((r) => r.review_overdue).length, "amber"],
  ];

  container.innerHTML = `
    <div class="page-header">
      <div class="page-title-wrap">
        <div class="page-eyebrow">Risk</div>
        <h1 class="page-title">Risk Register</h1>
        <p class="page-subtitle">Score = likelihood × impact, from 1 to 25. Risks furthest above appetite come first.</p>
      </div>
      ${canEdit ? `<div class="page-actions"><button class="btn btn-primary" id="rk-add">Add risk</button></div>` : ""}
    </div>

    <div class="grid-2" style="margin-bottom:10px;">
      <div class="card" style="margin:0;">
        <div class="card-header"><div><h2 class="card-title">Open risks with today's controls</h2><p class="card-desc">Likelihood up the side, impact along the bottom</p></div></div>
        <div class="card-body">${heatMap(open)}</div>
      </div>
      <div class="grid-2" style="align-content:stretch;">
        ${stats.map(([label, value, tone]) => `
          <div class="kpi-card"><span class="kpi-label">${label}</span><span class="kpi-value tnum" ${tone && value ? `style="color:var(--${tone}-700);"` : ""}>${value}</span></div>`).join("")}
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <div><h2 class="card-title">Risks</h2></div>
        <div style="display:flex;gap:8px;">
          <input class="input" id="rk-search" type="search" placeholder="Search risks" aria-label="Search risks" style="width:200px;" />
          <select class="select" id="rk-status" aria-label="Status" style="width:110px;">${options([["open", "Open"], ["closed", "Closed"], ["", "All"]], "open")}</select>
        </div>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Risk</th><th>Owner</th><th>Score</th><th>Response</th><th>Indicator</th><th>Next review</th><th>Actions</th></tr></thead>
          <tbody id="rk-rows"></tbody>
        </table>
      </div>
    </div>
  `;

  const done = (message) => {
    toast(message, "success");
    renderRisks(container);
  };
  const showRows = () => {
    const words = byId("rk-search").value.trim().toLowerCase();
    const status = byId("rk-status").value;
    const shown = data.risks.filter((r) => (!status || r.status === status)
      && [r.id, r.title, r.category, r.owner, r.platform_area, ...r.control_ids].join(" ").toLowerCase().includes(words));
    byId("rk-rows").innerHTML = shown.map((r) => riskRow(r, canEdit)).join("")
      || `<tr><td colspan="7" class="muted">${data.risks.length ? "No risks match." : "No risks have been added yet."}</td></tr>`;
  };
  byId("rk-search").addEventListener("input", showRows);
  byId("rk-status").addEventListener("change", showRows);
  showRows();

  byId("rk-add")?.addEventListener("click", () => openRiskForm(data, null, done));
  byId("rk-rows").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-act]");
    if (!btn) return;
    const r = data.risks.find((x) => x.id === btn.dataset.id);
    const act = btn.dataset.act;
    if (act === "edit") openRiskForm(data, r, done);
    else if (act === "review") openReview(r, done);
    else if (act === "history") openHistory(r);
    else openReason(r, act, done);
  });
}

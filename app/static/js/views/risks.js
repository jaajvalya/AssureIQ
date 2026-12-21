/** M10 Risks & KRIs + M11 Data Incidents & Live 72-Hour GDPR Breach Clocks. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDateTime, statusBadge } from "../core/formatters.js";
import { closeModal, openModal } from "../components/modal.js";
import { toast } from "../components/toast.js";

function countdown(iso) {
  if (!iso) return "—";
  const ms = new Date(iso).getTime() - Date.now();
  if (ms <= 0) return "EXPIRED";
  const h = Math.floor(ms / 3600000);
  const m = Math.floor((ms % 3600000) / 60000);
  const s = Math.floor((ms % 60000) / 1000);
  return `${String(h).padStart(2, "0")}h ${String(m).padStart(2, "0")}m ${String(s).padStart(2, "0")}s`;
}

export async function renderRisks(container) {
  const data = await apiGet("/api/risks-incidents");

  container.innerHTML = `
    <div class="page-header">
      <div class="page-title-wrap">
        <div class="page-eyebrow">Modules M10 &amp; M11 · FR-036..FR-040 · COSO KRIs &amp; GDPR Art. 33 / DPDP Breach Clocks</div>
        <h1 class="page-title">Compliance Risks, KRIs &amp; Regulatory Breach Clocks</h1>
        <p class="page-subtitle">Monitor data compliance risks against risk appetite with Green/Yellow/Red KRIs, and operate statutory 72-hour personal-data breach clocks linked to automated downstream lineage impact.</p>
      </div>
      <div class="page-actions">
        <button class="btn btn-primary" id="btn-new-inc">+ Record Data Incident / Breach</button>
      </div>
    </div>

    <!-- M11 Incidents & Live 72h Breach Clocks -->
    <div class="card" style="margin-bottom:20px;">
      <div class="card-header">
        <div>
          <h2 class="card-title">Incidents &amp; Statutory Breach Notification Clocks (M11 · RPT-08)</h2>
          <p class="card-desc">GDPR Art. 33 72-hour supervisory authority clock starts automatically at awareness time with downstream lineage scoping (FR-040)</p>
        </div>
      </div>
      <div class="card-body stack-16">
        ${data.incidents.map((inc) => `
          <div style="border:1px solid ${inc.personal_data_breach && inc.status !== "closed" ? "#FECACA" : "#E2E8F0"};border-radius:12px;padding:16px 18px;background:${inc.personal_data_breach && inc.status !== "closed" ? "#FFFBFB" : "#FFFFFF"};">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:16px;flex-wrap:wrap;">
              <div style="max-width:720px;">
                <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px;">
                  <span class="mono" style="font-weight:700;color:#1D4ED8;">${esc(inc.id)}</span>
                  ${statusBadge(inc.severity)}
                  ${statusBadge(inc.status)}
                  ${inc.personal_data_breach ? `<span class="badge badge-rose">Personal Data Breach (GDPR Art. 33)</span>` : `<span class="badge badge-slate">Non-Breach Data Incident</span>`}
                </div>
                <div style="font-size:15px;font-weight:700;color:#0F172A;">${esc(inc.title)}</div>
                <p style="margin:6px 0 8px;font-size:13px;color:#475569;">${esc(inc.summary)}</p>
                <div style="font-size:12px;color:#64748B;">
                  Owner: <strong>${esc(inc.owner)}</strong> · Awareness: ${fmtDateTime(inc.awareness_time)} · Est. Records: <strong>${inc.affected_records_est.toLocaleString()}</strong> · Root Asset: <span class="mono">${esc(inc.affected_assets)}</span>
                </div>
                ${inc.lineage_impact?.downstream_assets?.length ? `
                  <div style="margin-top:8px;font-size:12px;">
                    <span style="font-weight:600;color:#1E3A8A;">Lineage Blast Radius (FR-040):</span>
                    ${inc.lineage_impact.downstream_assets.map((d) => `<span class="badge badge-blue mono" style="margin:0 4px 4px 0;">${esc(d.name)}</span>`).join("")}
                  </div>
                ` : ""}
              </div>

              ${inc.personal_data_breach ? `
                <div style="text-align:right;min-width:220px;">
                  <div style="font-size:11px;font-weight:600;text-transform:uppercase;color:${inc.authority_notified_at ? "#047857" : "#B91C1C"};">
                    ${inc.authority_notified_at ? "Authority Notified On Time" : "72h Statutory Countdown"}
                  </div>
                  ${inc.authority_notified_at
                    ? `<div style="font-size:14px;font-weight:700;color:#047857;margin:4px 0;">${fmtDateTime(inc.authority_notified_at)}</div>`
                    : `<div class="clock-digits live-clock" data-deadline="${esc(inc.authority_deadline)}">${countdown(inc.authority_deadline)}</div>`}
                  <div style="font-size:11.5px;color:#64748B;margin-bottom:10px;">Deadline: ${fmtDateTime(inc.authority_deadline)}</div>
                  <div style="display:flex;gap:6px;justify-content:flex-end;flex-wrap:wrap;">
                    ${!inc.authority_notified_at ? `<button class="btn btn-primary btn-xs" data-notify="${esc(inc.id)}" data-target="authority">Log Authority Notice</button>` : ""}
                    ${!inc.individuals_notified_at ? `<button class="btn btn-secondary btn-xs" data-notify="${esc(inc.id)}" data-target="individuals">Log Individual Notice</button>` : `<span class="badge badge-emerald">Individuals Notified</span>`}
                  </div>
                </div>
              ` : ""}
            </div>
          </div>
        `).join("")}
      </div>
    </div>

    <!-- M10 Risk & KRI Register -->
    <div class="card">
      <div class="card-header">
        <div>
          <h2 class="card-title">Data Compliance Risk Register &amp; KRIs (M10 · FR-036..037)</h2>
          <p class="card-desc">Inherent vs residual scores against board appetite with Green/Yellow/Red triggers and pre-planned response actions</p>
        </div>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Risk &amp; Category</th>
              <th>Inherent → Residual</th>
              <th>Linked Controls</th>
              <th>KRI Metric &amp; Thresholds</th>
              <th>Status</th>
              <th>Pre-Planned Action</th>
            </tr>
          </thead>
          <tbody>
            ${data.risks.map((r) => `
              <tr>
                <td style="max-width:250px;"><span class="mono text-blue" style="font-weight:700;">${esc(r.id)}</span><span class="cell-title">${esc(r.title)}</span><span class="cell-sub">${esc(r.category)} · ${esc(r.platform_area)}</span></td>
                <td class="tnum"><div>${r.inherent_score} → <strong>${r.residual_score}</strong></div><span class="cell-sub">Appetite ≤ ${r.appetite_threshold}</span></td>
                <td class="mono">${esc(r.linked_controls)}</td>
                <td>
                  <span class="cell-title">${esc(r.kri_name)}</span>
                  <span class="cell-sub tnum">Current: <strong>${r.kri_current} ${esc(r.kri_unit)}</strong> (Green: ${r.kri_green_max}, Yellow: ${r.kri_yellow_max})</span>
                </td>
                <td>${statusBadge(r.kri_status)}</td>
                <td style="max-width:260px;font-size:12.5px;">${esc(r.preplanned_action)}</td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;

  // Live ticker for all active breach clocks
  const clocks = container.querySelectorAll(".live-clock");
  if (clocks.length) {
    const iv = setInterval(() => {
      if (!document.body.contains(clocks[0])) { clearInterval(iv); return; }
      clocks.forEach((el) => { el.textContent = countdown(el.dataset.deadline); });
    }, 1000);
  }

  container.querySelectorAll("[data-notify]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = btn.dataset.notify;
      const target = btn.dataset.target;
      const res = await apiPost(`/api/incidents/${id}/notify`, { target });
      toast(`Recorded ${target} notification timestamp (${fmtDateTime(res.notified_at)}) for ${id}.`, "success");
      renderRisks(container);
    });
  });

  document.getElementById("btn-new-inc")?.addEventListener("click", () => {
    openModal({
      title: "Record Data Incident / Personal Data Breach (FR-038..039)",
      bodyHtml: `
        <div class="form-grid">
          <div class="form-field full"><label>Incident Title</label><input class="input" id="inc-title" placeholder="e.g., Unauthorized S3 export of EU customer table" /></div>
          <div class="form-field">
            <label>Primary Affected Asset (Auto-Lineage Scope)</label>
            <select class="select" id="inc-asset">${data.assets.map((a) => `<option value="${esc(a.id)}">${esc(a.id)} — ${esc(a.name)}</option>`).join("")}</select>
          </div>
          <div class="form-field"><label>Severity</label><select class="select" id="inc-sev"><option value="critical">Critical</option><option value="high" selected>High</option><option value="medium">Medium</option></select></div>
          <div class="form-field"><label>Estimated Affected Records</label><input class="input" type="number" id="inc-rec" value="1250" /></div>
          <div class="form-field"><label>Owner</label><input class="input" id="inc-owner" value="Dr. Henrik Lind" /></div>
          <div class="form-field full">
            <label style="display:flex;align-items:center;gap:8px;cursor:pointer;">
              <input type="checkbox" id="inc-breach" checked />
              <span>Classify as Personal Data Breach (Starts GDPR Art. 33 72-Hour Notification Clock Immediately)</span>
            </label>
          </div>
          <div class="form-field full"><label>Incident Summary</label><textarea class="textarea" id="inc-sum" placeholder="Describe detection, containment, and initial impact assessment..."></textarea></div>
        </div>
      `,
      footerHtml: `<button class="btn btn-secondary" id="inc-cancel">Cancel</button><button class="btn btn-primary" id="inc-save">Log Incident &amp; Start Clock</button>`,
      onMount: () => {
        document.getElementById("inc-cancel").onclick = closeModal;
        document.getElementById("inc-save").onclick = async () => {
          const res = await apiPost("/api/incidents", {
            title: document.getElementById("inc-title").value,
            affected_assets: document.getElementById("inc-asset").value,
            severity: document.getElementById("inc-sev").value,
            affected_records_est: Number(document.getElementById("inc-rec").value),
            owner: document.getElementById("inc-owner").value,
            personal_data_breach: document.getElementById("inc-breach").checked,
            summary: document.getElementById("inc-sum").value,
          });
          closeModal();
          toast(`Incident ${res.id} logged.${res.authority_deadline ? ` 72-hour GDPR clock started (due ${fmtDateTime(res.authority_deadline)}).` : ""}`, "warning");
          renderRisks(container);
        };
      },
    });
  });
}

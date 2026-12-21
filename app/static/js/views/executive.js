/** Executive Posture & Reporting Dashboard (M12, RPT-01..RPT-15). */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDateTime, statusBadge } from "../core/formatters.js";
import { state } from "../core/state.js";
import { renderPostureGauge } from "../components/charts.js";
import { toast } from "../components/toast.js";

function formatCountdown(deadlineIso) {
  if (!deadlineIso) return "—";
  const ms = new Date(deadlineIso).getTime() - Date.now();
  if (ms <= 0) return "OVERDUE";
  const hrs = Math.floor(ms / 3600000);
  const mins = Math.floor((ms % 3600000) / 60000);
  const secs = Math.floor((ms % 60000) / 1000);
  return `${String(hrs).padStart(2, "0")}h ${String(mins).padStart(2, "0")}m ${String(secs).padStart(2, "0")}s`;
}

export async function renderExecutive(container, navigate) {
  const data = await apiGet("/api/dashboard");
  state.dashboardCache = data;
  const k = data.kpis;
  const activeBreach = data.active_breaches?.[0] || null;

  container.innerHTML = `
    <div class="page-header">
      <div class="page-title-wrap">
        <div class="page-eyebrow">Module M12 · Board &amp; Executive Reporting (RPT-01..RPT-15)</div>
        <h1 class="page-title">Enterprise Data Platform Compliance Posture</h1>
        <p class="page-subtitle">Real-time control effectiveness, obligation coverage, automated gate telemetry, and regulatory readiness across all 10 EDP areas.</p>
      </div>
      <div class="page-actions">
        <button class="btn btn-secondary" id="btn-run-uat-quick">Verify 15 UAT Scenarios</button>
        <button class="btn btn-primary" id="btn-gen-board-report">Generate Board Report (RPT-01)</button>
      </div>
    </div>

    ${activeBreach ? `
      <div class="breach-banner" style="margin-bottom:20px;">
        <div>
          <div style="display:flex;align-items:center;gap:8px;margin-bottom:4px;">
            <span class="badge badge-rose">GDPR Art. 33 Statutory 72-Hour Breach Clock</span>
            <span class="mono muted">${esc(activeBreach.id)}</span>
          </div>
          <div style="font-weight:700;font-size:15px;color:#0F172A;">${esc(activeBreach.title)}</div>
          <div class="muted" style="font-size:12.5px;margin-top:2px;">Owner: ${esc(activeBreach.owner)} · Est. ${activeBreach.affected_records_est.toLocaleString()} records · Awareness: ${fmtDateTime(activeBreach.awareness_time)}</div>
        </div>
        <div style="display:flex;align-items:center;gap:18px;">
          <div style="text-align:right;">
            <div style="font-size:11px;font-weight:600;text-transform:uppercase;color:#B91C1C;">Time Remaining</div>
            <div class="clock-digits" id="exec-breach-clock" data-deadline="${esc(activeBreach.authority_deadline)}">${formatCountdown(activeBreach.authority_deadline)}</div>
          </div>
          <button class="btn btn-danger-soft btn-sm" id="btn-goto-breach">Manage Breach Clock →</button>
        </div>
      </div>
    ` : ""}

    <!-- Executive KPI Row -->
    <div class="grid-4" style="margin-bottom:20px;">
      <div class="kpi-card">
        <div class="kpi-top">
          <span class="kpi-label">Obligation Coverage (M01/M02)</span>
          <span class="badge ${k.unmapped_obligations > 0 ? "badge-amber" : "badge-emerald"}">${k.unmapped_obligations} gap</span>
        </div>
        <div class="kpi-value">${k.obligation_coverage_pct}%</div>
        <div class="kpi-foot">${k.total_obligations - k.unmapped_obligations} of ${k.total_obligations} obligations mapped to controls</div>
      </div>

      <div class="kpi-card">
        <div class="kpi-top">
          <span class="kpi-label">Control Effectiveness (M05)</span>
          <span class="badge badge-blue">${k.automated_controls_pct}% automated</span>
        </div>
        <div class="kpi-value">${k.effective_controls}<span style="font-size:16px;color:#64748B;font-weight:500;"> / ${k.total_controls}</span></div>
        <div class="kpi-foot">${k.control_effectiveness_pct}% operating effectively · ${k.orphan_controls} orphan</div>
      </div>

      <div class="kpi-card">
        <div class="kpi-top">
          <span class="kpi-label">Open Issues &amp; Red KRIs (M09/M10)</span>
          <span class="badge ${k.critical_issues > 0 ? "badge-rose" : "badge-emerald"}">${k.critical_issues} critical</span>
        </div>
        <div class="kpi-value">${k.open_issues}</div>
        <div class="kpi-foot">${k.red_kris} KRI(s) breaching risk appetite threshold</div>
      </div>

      <div class="kpi-card">
        <div class="kpi-top">
          <span class="kpi-label">Evidence &amp; Active Waivers (M07/M08)</span>
          <span class="badge ${k.stale_evidence > 0 ? "badge-amber" : "badge-emerald"}">${k.stale_evidence} stale</span>
        </div>
        <div class="kpi-value">${k.evidence_total}</div>
        <div class="kpi-foot">${k.active_waivers} active waiver(s) · ${k.pending_waivers} pending approval</div>
      </div>
    </div>

    <div class="grid-12" style="margin-bottom:20px;">
      <!-- Left: 10 EDP Areas Posture Matrix -->
      <div class="card span-8">
        <div class="card-header">
          <div>
            <h2 class="card-title">Posture Across All 10 EDP Areas (A01–A10)</h2>
            <p class="card-desc">Click any Enterprise Data Platform area to inspect its elements, controls, measures, and evidence.</p>
          </div>
          <span class="badge badge-blue">45 Elements Monitored</span>
        </div>
        <div class="card-body">
          <div style="display:flex;align-items:center;gap:24px;margin-bottom:18px;flex-wrap:wrap;">
            ${renderPostureGauge(data.posture_score, "EDP Posture")}
            <div style="flex:1;min-width:240px;display:grid;grid-template-columns:repeat(2,1fr);gap:10px;">
              ${Object.entries(data.obligations_by_type).map(([type, stat]) => {
                const pct = Math.round((stat.mapped / Math.max(1, stat.total)) * 100);
                return `
                  <div style="padding:10px 12px;border:1px solid #E2E8F0;border-radius:9px;background:#FAFBFD;">
                    <div style="display:flex;justify-content:space-between;font-size:12px;font-weight:600;text-transform:capitalize;margin-bottom:6px;">
                      <span>${esc(type)}</span>
                      <span class="text-blue tnum">${stat.mapped}/${stat.total} (${pct}%)</span>
                    </div>
                    <div class="progress-track"><div class="progress-fill" style="width:${pct}%"></div></div>
                  </div>
                `;
              }).join("")}
            </div>
          </div>

          <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;">
            ${data.areas_summary.map((a) => {
              const barCls = a.score >= 95 ? "" : a.score >= 88 ? "amber" : "rose";
              return `
                <button class="area-pill" data-open-area="${esc(a.area_code)}">
                  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
                    <span class="mono" style="color:#1D4ED8;font-weight:700;">${esc(a.area_code)}</span>
                    <span class="tnum" style="font-weight:700;font-size:13px;color:#0F172A;">${a.score}%</span>
                  </div>
                  <div style="font-weight:600;font-size:12.5px;color:#0F172A;margin-bottom:7px;">${esc(a.area_name)}</div>
                  <div class="progress-track"><div class="progress-fill ${barCls}" style="width:${a.score}%"></div></div>
                  <div style="font-size:11px;color:#64748B;margin-top:6px;">
                    ${a.compliant} compliant · ${a.attention} attention · ${a.non_compliant} non-compliant
                  </div>
                </button>
              `;
            }).join("")}
          </div>
        </div>
      </div>

      <!-- Right: Live Gate Enforcement Stream + Top KRIs -->
      <div class="span-4 stack-16">
        <div class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Recent Policy Gate Decisions</h2>
              <p class="card-desc">Live inline enforcement across catalog, CI/CD &amp; AI</p>
            </div>
            <button class="btn btn-soft-blue btn-xs" id="btn-goto-policies">Simulate</button>
          </div>
          <div class="card-body flush">
            <div style="divide-y:1px solid #EDF2F7;">
              ${data.recent_decisions.slice(0, 6).map((d) => `
                <div style="padding:11px 16px;border-bottom:1px solid #EDF2F7;">
                  <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
                    <span class="mono" style="font-weight:600;color:#0F172A;">${esc(d.object_asset)}</span>
                    ${statusBadge(d.outcome)}
                  </div>
                  <div style="font-size:12px;color:#475569;margin-top:3px;">${esc(d.reason)}</div>
                  <div style="font-size:11px;color:#94A3B8;margin-top:4px;">${esc(d.enforcement_point)} · ${esc(d.policy_id)} · ${d.latency_ms}ms</div>
                </div>
              `).join("")}
            </div>
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Archived Board Packs (RPT-01)</h2>
              <p class="card-desc">Scheduled executive posture snapshots</p>
            </div>
          </div>
          <div class="card-body flush">
            ${data.board_reports.slice(0, 4).map((r) => `
              <div style="padding:11px 16px;border-bottom:1px solid #EDF2F7;display:flex;justify-content:space-between;align-items:center;gap:10px;">
                <div>
                  <div style="font-size:12.5px;font-weight:600;color:#0F172A;">${esc(r.title)}</div>
                  <div style="font-size:11px;color:#64748B;">${esc(r.generated_by)} · ${fmtDateTime(r.generated_at)}</div>
                </div>
                <span class="badge badge-blue tnum">${r.posture_score}%</span>
              </div>
            `).join("")}
          </div>
        </div>
      </div>
    </div>

    <!-- Top Risks & KRIs Summary Table -->
    <div class="card">
      <div class="card-header">
        <div>
          <h2 class="card-title">Data Compliance Risks &amp; Key Risk Indicators (M10)</h2>
          <p class="card-desc">Monitored against board-approved risk appetite and automated trigger actions</p>
        </div>
        <button class="btn btn-secondary btn-sm" id="btn-goto-risks">Open Risk &amp; Incident Center</button>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Risk</th>
              <th>Area</th>
              <th>Residual / Appetite</th>
              <th>Key Risk Indicator (KRI)</th>
              <th>Status</th>
              <th>Pre-Planned Trigger Action</th>
            </tr>
          </thead>
          <tbody>
            ${data.top_risks.map((r) => `
              <tr>
                <td><span class="mono muted">${esc(r.id)}</span><span class="cell-title">${esc(r.title)}</span></td>
                <td><span class="badge badge-slate">${esc(r.platform_area)}</span></td>
                <td class="tnum"><strong>${r.residual_score}</strong> <span class="muted">/ ${r.appetite_threshold} max</span></td>
                <td><span class="cell-title">${esc(r.kri_name)}</span><span class="cell-sub tnum">Current: <strong>${r.kri_current} ${esc(r.kri_unit)}</strong></span></td>
                <td>${statusBadge(r.kri_status)}</td>
                <td style="font-size:12.5px;max-width:300px;">${esc(r.preplanned_action)}</td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;

  // Wire live breach countdown ticker
  const clockEl = document.getElementById("exec-breach-clock");
  if (clockEl) {
    const deadline = clockEl.dataset.deadline;
    const interval = setInterval(() => {
      if (!document.body.contains(clockEl)) {
        clearInterval(interval);
        return;
      }
      clockEl.textContent = formatCountdown(deadline);
    }, 1000);
  }

  container.querySelectorAll("[data-open-area]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.selectedEdpArea = btn.dataset.openArea;
      navigate("edp-areas");
    });
  });

  document.getElementById("btn-goto-policies")?.addEventListener("click", () => navigate("policies"));
  document.getElementById("btn-goto-risks")?.addEventListener("click", () => navigate("risks"));
  document.getElementById("btn-goto-breach")?.addEventListener("click", () => navigate("risks"));
  document.getElementById("btn-run-uat-quick")?.addEventListener("click", () => navigate("governance"));

  document.getElementById("btn-gen-board-report")?.addEventListener("click", async () => {
    const res = await apiPost("/api/reports/board", {});
    toast(`Board Report ${res.id} generated and archived (${res.posture_score}% posture).`, "success");
    renderExecutive(container, navigate);
  });
}

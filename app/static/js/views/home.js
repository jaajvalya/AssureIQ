/** Pramaan Home — Visual Status Command Center & Executive Dashboards. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDateTime, statusBadge } from "../core/formatters.js";
import { state } from "../core/state.js";
import {
  renderMaturityBarChart,
  renderMiniRing,
  renderMultiDonut,
  renderPostureGauge,
  renderSparkline,
  renderTrendAreaChart,
} from "../components/charts.js";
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

function statusPillClass(level) {
  if (level === "healthy") return "status-hero-healthy";
  if (level === "critical") return "status-hero-critical";
  return "status-hero-attention";
}

function dotClass(level) {
  if (level === "healthy") return "dot-emerald";
  if (level === "critical") return "dot-rose";
  return "dot-amber";
}

export async function renderHome(container, navigate) {
  const data = await apiGet("/api/dashboard");
  state.dashboardCache = data;

  const k = data.kpis;
  const ov = data.overall_status || { level: "healthy", label: "Nominal", summary: "" };
  const cb = data.controls_breakdown || { effective: 0, partially_effective: 0, deficient: 0, not_tested: 0, by_automation: { automated: 0, semi_automated: 0, manual: 0 } };
  const gs = data.gate_summary || { total: 0, allow: 0, warn: 0, quarantine: 0, block: 0, break_glass: 0, avg_latency_ms: 0, pass_rate_pct: 100 };
  const ib = data.issues_breakdown || { open_total: 0, overdue: 0, by_severity: { critical: 0, high: 0, medium: 0, low: 0 } };
  const rs = data.risk_summary || { total: 0, green: 0, yellow: 0, red: 0, over_appetite: 0 };
  const es = data.element_status || { compliant: 0, attention: 0, non_compliant: 0, total: 45 };
  const intg = data.integrations_summary || { connected: 0, failed: 0, total: 0, records: 0 };
  const chainValid = Boolean(data.chain_status?.verified);
  const chainCount = data.chain_status?.total_entries || 0;
  const activeBreach = data.active_breaches?.[0] || null;

  const totalCtls = Math.max(1, k.total_controls);
  const autoPct = Math.round((cb.by_automation.automated / totalCtls) * 100);
  const semiPct = Math.round((cb.by_automation.semi_automated / totalCtls) * 100);
  const manualPct = k.total_controls ? Math.max(0, 100 - autoPct - semiPct) : 0;

  const elCompPct = Math.round((es.compliant / Math.max(1, es.total)) * 100);
  const elAttnPct = Math.round((es.attention / Math.max(1, es.total)) * 100);
  const elNonPct = es.total ? Math.max(0, 100 - elCompPct - elAttnPct) : 0;

  const gateDenom = Math.max(1, gs.total);
  const gateAllowPct = Math.round((gs.allow / gateDenom) * 100);
  const gateWarnPct = Math.round((gs.warn / gateDenom) * 100);
  const gateQuarPct = Math.round((gs.quarantine / gateDenom) * 100);
  const gateBlockPct = gs.total ? Math.max(0, 100 - gateAllowPct - gateWarnPct - gateQuarPct) : 0;

  const maturityGaps = (data.maturity || []).filter((m) => m.current_tier < m.target_tier).length;
  const avgMaturity = data.maturity?.length
    ? (data.maturity.reduce((s, m) => s + m.current_tier, 0) / data.maturity.length).toFixed(1)
    : "—";

  const controlDonut = renderMultiDonut(
    [
      { label: "Effective", value: cb.effective, color: "#059669" },
      { label: "Partially Effective", value: cb.partially_effective, color: "#D97706" },
      { label: "Deficient", value: cb.deficient, color: "#DC2626" },
      { label: "Not Tested", value: cb.not_tested, color: "#94A3B8" },
    ],
    `${k.control_effectiveness_pct}%`,
    "Effective",
    124
  );

  const openSevDenom = Math.max(1, ib.open_total);
  const sevCritPct = Math.round((ib.by_severity.critical / openSevDenom) * 100);
  const sevHighPct = Math.round((ib.by_severity.high / openSevDenom) * 100);
  const sevMedPct = Math.round((ib.by_severity.medium / openSevDenom) * 100);
  const sevLowPct = ib.open_total ? Math.max(0, 100 - sevCritPct - sevHighPct - sevMedPct) : 0;

  container.innerHTML = `
    <!-- Executive Visual Status Hero Bar -->
    <div class="home-hero-bar">
      <div class="home-hero-left">
        <div class="home-hero-eyebrow">
          <span class="home-status-pill ${statusPillClass(ov.level)}">
            <span class="dot ${dotClass(ov.level)}"></span>
            ${esc(ov.label)}
          </span>
          <span class="muted" style="font-size:11.5px;">Pramaan Enterprise Command · ${esc(state.user.name)} · ${esc(state.user.persona_name)}</span>
        </div>
        <h1 class="page-title" style="margin-top:4px;">Compliance Operations Home &amp; Executive Dashboards</h1>
        <p class="page-subtitle" style="margin-top:2px;">${esc(ov.summary)} Live telemetry across 10 EDP areas, 15 compliance modules, policy gates, and immutable evidence.</p>
      </div>
      <div class="page-actions">
        <button class="btn btn-secondary btn-sm" id="home-btn-exec">Detailed Board View →</button>
        <button class="btn btn-soft-blue btn-sm" id="home-btn-uat">Verify 15 UATs</button>
        <button class="btn btn-primary btn-sm" id="home-btn-board">Generate Board Pack (RPT-01)</button>
      </div>
    </div>

    <!-- Live Platform Heartbeat Strip -->
    <div class="heartbeat-strip">
      <button class="heartbeat-chip" data-nav="governance">
        <span class="dot ${chainValid ? "dot-emerald" : "dot-rose"}"></span>
        <span><strong>Audit Chain:</strong> ${chainValid ? `Verified (${chainCount} blocks)` : "Tamper Alert"}</span>
      </button>
      <button class="heartbeat-chip" data-nav="policies">
        <span class="dot dot-blue"></span>
        <span><strong>Policy Gates:</strong> ${gs.pass_rate_pct}% pass · ${gs.avg_latency_ms}ms avg</span>
      </button>
      <button class="heartbeat-chip" data-nav="monitoring">
        <span class="dot ${k.measures_on_target === k.measures_total ? "dot-emerald" : "dot-amber"}"></span>
        <span><strong>SP 800-55 Measures:</strong> ${k.measures_on_target}/${k.measures_total} on target</span>
      </button>
      <button class="heartbeat-chip" data-nav="evidence">
        <span class="dot ${k.stale_evidence > 0 ? "dot-amber" : "dot-emerald"}"></span>
        <span><strong>WORM Vault:</strong> ${k.evidence_total} SHA-256 artifacts (${k.stale_evidence} stale)</span>
      </button>
      <button class="heartbeat-chip" data-nav="governance">
        <span class="dot ${intg.failed > 0 ? "dot-amber" : intg.connected > 0 ? "dot-emerald" : "dot-slate"}"></span>
        <span><strong>Connectors:</strong> ${intg.connected} of ${intg.total} connected · ${intg.records.toLocaleString()} records</span>
      </button>
    </div>

    ${activeBreach ? `
      <div class="breach-banner" style="margin-bottom:10px;">
        <div>
          <div style="display:flex;align-items:center;gap:8px;margin-bottom:3px;">
            <span class="badge badge-rose">GDPR Art. 33 Statutory 72-Hour Clock Active</span>
            <span class="mono muted">${esc(activeBreach.id)}</span>
          </div>
          <div style="font-weight:700;font-size:14px;color:#0F172A;">${esc(activeBreach.title)}</div>
          <div class="muted" style="font-size:12px;">Owner: ${esc(activeBreach.owner)} · Est. ${activeBreach.affected_records_est.toLocaleString()} records · Awareness: ${fmtDateTime(activeBreach.awareness_time)}</div>
        </div>
        <div style="display:flex;align-items:center;gap:14px;">
          <div style="text-align:right;">
            <div style="font-size:10.5px;font-weight:600;text-transform:uppercase;color:#B91C1C;">Notification Deadline</div>
            <div class="clock-digits" id="home-breach-clock" data-deadline="${esc(activeBreach.authority_deadline)}">${formatCountdown(activeBreach.authority_deadline)}</div>
          </div>
          <button class="btn btn-danger-soft btn-sm" data-nav="risks">Manage Clock →</button>
        </div>
      </div>
    ` : ""}

    <!-- Row 1: 6 Visual Executive KPI Tiles -->
    <div class="home-kpi-grid" style="margin-bottom:10px;">
      <button class="kpi-card kpi-interactive" data-nav="executive">
        <div class="kpi-top">
          <span class="kpi-label">EDP Posture Score</span>
          <span class="badge ${data.posture_score >= 95 ? "badge-emerald" : "badge-blue"}">Target 95%</span>
        </div>
        <div class="home-kpi-body">
          <div>
            <div class="kpi-value">${data.posture_score}%</div>
            <div class="kpi-foot">${es.compliant}/${es.total} elements compliant</div>
          </div>
          ${renderMiniRing(data.posture_score, data.posture_score >= 95 ? "#059669" : "#1D4ED8")}
        </div>
      </button>

      <button class="kpi-card kpi-interactive" data-nav="obligations">
        <div class="kpi-top">
          <span class="kpi-label">Obligation Coverage</span>
          <span class="badge ${k.unmapped_obligations > 0 ? "badge-amber" : "badge-emerald"}">${k.unmapped_obligations} gap</span>
        </div>
        <div class="home-kpi-body">
          <div>
            <div class="kpi-value">${k.obligation_coverage_pct}%</div>
            <div class="kpi-foot">${k.total_obligations - k.unmapped_obligations} of ${k.total_obligations} mapped</div>
          </div>
          ${renderMiniRing(k.obligation_coverage_pct, k.unmapped_obligations > 0 ? "#D97706" : "#059669")}
        </div>
      </button>

      <button class="kpi-card kpi-interactive" data-nav="controls">
        <div class="kpi-top">
          <span class="kpi-label">Control Effectiveness</span>
          <span class="badge badge-blue">${k.automated_controls_pct}% auto</span>
        </div>
        <div class="home-kpi-body">
          <div>
            <div class="kpi-value">${k.effective_controls}<span class="home-kpi-denom">/${k.total_controls}</span></div>
            <div class="kpi-foot">${k.control_effectiveness_pct}% operating effectively</div>
          </div>
          ${renderMiniRing(k.control_effectiveness_pct, "#2563EB")}
        </div>
      </button>

      <button class="kpi-card kpi-interactive" data-nav="policies">
        <div class="kpi-top">
          <span class="kpi-label">Policy Gate Pass Rate</span>
          <span class="badge badge-slate">${gs.avg_latency_ms}ms</span>
        </div>
        <div class="home-kpi-body">
          <div>
            <div class="kpi-value">${gs.pass_rate_pct}%</div>
            <div class="kpi-foot">${gs.block + gs.quarantine} blocked/quarantined of ${gs.total}</div>
          </div>
          ${renderMiniRing(gs.pass_rate_pct, "#1D4ED8")}
        </div>
      </button>

      <button class="kpi-card kpi-interactive" data-nav="issues">
        <div class="kpi-top">
          <span class="kpi-label">Open Issues &amp; Red KRIs</span>
          <span class="badge ${k.critical_issues > 0 || rs.red > 0 ? "badge-rose" : "badge-emerald"}">${k.critical_issues} crit</span>
        </div>
        <div class="home-kpi-body">
          <div>
            <div class="kpi-value">${k.open_issues}</div>
            <div class="kpi-foot">${rs.red} Red KRI · ${ib.overdue} overdue</div>
          </div>
          ${renderMiniRing(Math.max(8, 100 - k.open_issues * 12), k.critical_issues > 0 ? "#DC2626" : "#D97706")}
        </div>
      </button>

      <button class="kpi-card kpi-interactive" data-nav="evidence">
        <div class="kpi-top">
          <span class="kpi-label">WORM Evidence &amp; Waivers</span>
          <span class="badge ${k.pending_waivers > 0 ? "badge-amber" : "badge-emerald"}">${k.pending_waivers} pend</span>
        </div>
        <div class="home-kpi-body">
          <div>
            <div class="kpi-value">${k.evidence_total}</div>
            <div class="kpi-foot">${k.active_waivers} active waiver · ${k.stale_evidence} stale</div>
          </div>
          ${renderMiniRing(((k.evidence_total - k.stale_evidence) / Math.max(1, k.evidence_total)) * 100, "#059669")}
        </div>
      </button>
    </div>

    <!-- Row 2: Primary Executive Dashboards -->
    <div class="grid-12" style="margin-bottom:10px;">
      <!-- Executive Posture Gauge & Trajectory -->
      <div class="card span-4">
        <div class="card-header">
          <div>
            <h2 class="card-title">Executive Posture &amp; Trajectory</h2>
            <p class="card-desc">Composite score across 45 EDP elements vs 95% target</p>
          </div>
          <span class="badge badge-blue tnum">${es.total} Elements</span>
        </div>
        <div class="card-body">
          <div style="display:flex;align-items:center;gap:14px;margin-bottom:10px;">
            ${renderPostureGauge(data.posture_score, "Live Posture", 124)}
            <div style="flex:1;min-width:130px;">
              <div style="font-size:11px;font-weight:600;color:#64748B;text-transform:uppercase;letter-spacing:0.04em;margin-bottom:6px;">Element Health Mix</div>
              <div class="stacked-bar" style="margin-bottom:8px;">
                <span style="width:${elCompPct}%;background:#059669;" title="Compliant: ${es.compliant}"></span>
                <span style="width:${elAttnPct}%;background:#D97706;" title="Attention: ${es.attention}"></span>
                <span style="width:${elNonPct}%;background:#DC2626;" title="Non-Compliant: ${es.non_compliant}"></span>
              </div>
              <div class="legend-stack">
                <div class="legend-row"><span><i class="legend-dot" style="background:#059669;"></i>Compliant</span><strong class="tnum">${es.compliant}</strong></div>
                <div class="legend-row"><span><i class="legend-dot" style="background:#D97706;"></i>Attention</span><strong class="tnum">${es.attention}</strong></div>
                <div class="legend-row"><span><i class="legend-dot" style="background:#DC2626;"></i>Non-Compliant</span><strong class="tnum">${es.non_compliant}</strong></div>
              </div>
            </div>
          </div>
          <div style="border-top:1px solid #EDF2F7;padding-top:8px;">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
              <span style="font-size:11.5px;font-weight:600;color:#334155;">Board Reporting Trend</span>
              <span style="font-size:11px;color:#059669;font-weight:600;">Target: 95.0%</span>
            </div>
            ${renderTrendAreaChart(data.posture_trend, 95) || `<div class="muted" style="font-size:12px;">Shown after the first board report.</div>`}
          </div>
        </div>
      </div>

      <!-- 10 EDP Areas Visual Compliance Bar Chart -->
      <div class="card span-4">
        <div class="card-header">
          <div>
            <h2 class="card-title">10 EDP Areas Scoreboard (A01–A10)</h2>
            <p class="card-desc">Click any area to drill into elements &amp; assets</p>
          </div>
          <button class="btn btn-secondary btn-xs" data-nav="edp-areas">Explore →</button>
        </div>
        <div class="card-body">
          <div class="edp-bar-list">
            ${data.areas_summary
              .map((a) => {
                const fillColor = a.score >= 95 ? "#059669" : a.score >= 90 ? "#2563EB" : "#D97706";
                const pillTone = a.non_compliant > 0 ? "badge-rose" : a.attention > 0 ? "badge-amber" : "badge-emerald";
                const pillTxt = a.non_compliant > 0 ? `${a.non_compliant} NC` : a.attention > 0 ? `${a.attention} Attn` : "OK";
                return `
                  <button class="edp-bar-row" data-open-area="${esc(a.area_code)}">
                    <span class="mono edp-bar-code">${esc(a.area_code)}</span>
                    <span class="edp-bar-name" title="${esc(a.area_name)}">${esc(a.area_name)}</span>
                    <div class="edp-bar-track">
                      <div class="edp-bar-target" style="left:95%;" title="95% Target"></div>
                      <div class="edp-bar-fill" style="width:${a.score}%;background:${fillColor};"></div>
                    </div>
                    <span class="tnum edp-bar-score">${a.score}%</span>
                    <span class="badge ${pillTone}" style="min-width:46px;justify-content:center;">${pillTxt}</span>
                  </button>
                `;
              })
              .join("")}
          </div>
        </div>
      </div>

      <!-- Executive Attention & Action Queue -->
      <div class="card span-4">
        <div class="card-header">
          <div>
            <h2 class="card-title">Executive Action Queue</h2>
            <p class="card-desc">Prioritized items requiring sign-off or remediation</p>
          </div>
          <span class="badge ${(data.action_queue || []).length ? "badge-rose" : "badge-emerald"} tnum">${(data.action_queue || []).length} open</span>
        </div>
        <div class="card-body">
          ${(data.action_queue || []).length
            ? `<div class="action-queue-list">
                ${data.action_queue
                  .map((item) => {
                    const tone = item.severity === "critical" ? "aq-critical" : item.severity === "high" ? "aq-high" : item.severity === "warning" ? "aq-warning" : "aq-info";
                    const bTone = item.severity === "critical" ? "badge-rose" : item.severity === "high" || item.severity === "warning" ? "badge-amber" : "badge-blue";
                    return `
                      <button class="action-queue-item ${tone}" data-nav="${esc(item.route)}">
                        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:2px;">
                          <span class="badge ${bTone}">${esc(item.tag)}</span>
                          <span style="font-size:11px;color:#1D4ED8;font-weight:600;white-space:nowrap;">Open →</span>
                        </div>
                        <div class="aq-title">${esc(item.title)}</div>
                        <div class="aq-detail">${esc(item.detail)}</div>
                      </button>
                    `;
                  })
                  .join("")}
              </div>`
            : `<div style="padding:18px 8px;text-align:center;color:#059669;font-weight:600;font-size:13px;">Nothing needs attention.</div>`}
        </div>
      </div>
    </div>

    <!-- Row 3: Executive Analytical Dashboards -->
    <div class="grid-3" style="margin-bottom:10px;">
      <!-- Control Effectiveness & Automation -->
      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Control Health &amp; Automation</h2>
            <p class="card-desc">Unified Control Framework effectiveness split</p>
          </div>
          <button class="btn btn-secondary btn-xs" data-nav="controls">Library →</button>
        </div>
        <div class="card-body">
          <div style="display:flex;align-items:center;gap:14px;margin-bottom:10px;">
            ${controlDonut}
            <div style="flex:1;" class="legend-stack">
              <div class="legend-row"><span><i class="legend-dot" style="background:#059669;"></i>Effective</span><strong class="tnum">${cb.effective}</strong></div>
              <div class="legend-row"><span><i class="legend-dot" style="background:#D97706;"></i>Partially Effective</span><strong class="tnum">${cb.partially_effective}</strong></div>
              <div class="legend-row"><span><i class="legend-dot" style="background:#DC2626;"></i>Deficient</span><strong class="tnum">${cb.deficient}</strong></div>
              <div class="legend-row"><span><i class="legend-dot" style="background:#94A3B8;"></i>Not Tested</span><strong class="tnum">${cb.not_tested}</strong></div>
            </div>
          </div>
          <div style="border-top:1px solid #EDF2F7;padding-top:8px;">
            <div style="display:flex;justify-content:space-between;font-size:11.5px;margin-bottom:5px;">
              <span style="font-weight:600;color:#334155;">Automation Coverage</span>
              <span class="tnum muted">${autoPct}% Auto · ${semiPct}% Semi · ${manualPct}% Manual</span>
            </div>
            <div class="stacked-bar">
              <span style="width:${autoPct}%;background:#1D4ED8;" title="Automated: ${cb.by_automation.automated}"></span>
              <span style="width:${semiPct}%;background:#60A5FA;" title="Semi-Automated: ${cb.by_automation.semi_automated}"></span>
              <span style="width:${manualPct}%;background:#CBD5E1;" title="Manual: ${cb.by_automation.manual}"></span>
            </div>
          </div>
        </div>
      </div>

      <!-- Risk Appetite & Issue Severity Dashboard -->
      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Risk Appetite &amp; Issue Severity</h2>
            <p class="card-desc">KRI RAG status and residual score vs appetite</p>
          </div>
          <button class="btn btn-secondary btn-xs" data-nav="risks">Risks →</button>
        </div>
        <div class="card-body">
          <div class="rag-pill-row" style="margin-bottom:10px;">
            <div class="rag-tile rag-red"><span class="rag-num tnum">${rs.red}</span><span class="rag-lbl">Red KRIs</span></div>
            <div class="rag-tile rag-amber"><span class="rag-num tnum">${rs.yellow}</span><span class="rag-lbl">Amber KRIs</span></div>
            <div class="rag-tile rag-emerald"><span class="rag-num tnum">${rs.green}</span><span class="rag-lbl">Green KRIs</span></div>
          </div>
          <div style="display:flex;flex-direction:column;gap:6px;margin-bottom:10px;">
            ${(data.top_risks || [])
              .slice(0, 3)
              .map((r) => {
                const maxScale = 25;
                const resPct = Math.min(100, Math.round((r.residual_score / maxScale) * 100));
                const appPct = Math.min(100, Math.round((r.appetite_threshold / maxScale) * 100));
                const over = r.residual_score > r.appetite_threshold;
                return `
                  <div>
                    <div style="display:flex;justify-content:space-between;font-size:11.5px;margin-bottom:3px;">
                      <span style="font-weight:600;color:#0F172A;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:68%;">${esc(r.title)}</span>
                      <span class="tnum" style="font-weight:600;color:${over ? "#B91C1C" : "#334155"};">${r.residual_score}/${r.appetite_threshold}</span>
                    </div>
                    <div class="edp-bar-track" style="height:7px;">
                      <div class="edp-bar-target" style="left:${appPct}%;background:#0F172A;" title="Appetite max: ${r.appetite_threshold}"></div>
                      <div class="edp-bar-fill" style="width:${resPct}%;background:${over ? "#DC2626" : "#2563EB"};"></div>
                    </div>
                  </div>
                `;
              })
              .join("")}
          </div>
          <div style="border-top:1px solid #EDF2F7;padding-top:8px;">
            <div style="display:flex;justify-content:space-between;font-size:11.5px;margin-bottom:5px;">
              <span style="font-weight:600;color:#334155;">Open Issues by Severity (${ib.open_total})</span>
              <span class="tnum muted">${ib.by_severity.critical}C · ${ib.by_severity.high}H · ${ib.by_severity.medium}M · ${ib.by_severity.low}L</span>
            </div>
            <div class="stacked-bar">
              <span style="width:${sevCritPct}%;background:#DC2626;"></span>
              <span style="width:${sevHighPct}%;background:#D97706;"></span>
              <span style="width:${sevMedPct}%;background:#3B82F6;"></span>
              <span style="width:${sevLowPct}%;background:#94A3B8;"></span>
            </div>
          </div>
        </div>
      </div>

      <!-- NIST CSF 2.0 Maturity vs Target -->
      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">NIST CSF 2.0 Maturity (A01–A10)</h2>
            <p class="card-desc">Current tier vs target tier · Avg Tier ${avgMaturity}</p>
          </div>
          <button class="btn btn-secondary btn-xs" data-nav="assurance">Assurance →</button>
        </div>
        <div class="card-body">
          ${renderMaturityBarChart(data.maturity || [])}
          <div style="display:flex;justify-content:space-between;align-items:center;margin-top:8px;padding-top:8px;border-top:1px solid #EDF2F7;font-size:11.5px;">
            <div style="display:flex;align-items:center;gap:10px;">
              <span style="display:inline-flex;align-items:center;gap:4px;"><i class="legend-dot" style="background:#059669;"></i>At Target</span>
              <span style="display:inline-flex;align-items:center;gap:4px;"><i class="legend-dot" style="background:#2563EB;"></i>Below Target</span>
              <span style="display:inline-flex;align-items:center;gap:4px;"><i class="legend-dot" style="background:#DBEAFE;border:1px solid #93C5FD;"></i>Target</span>
            </div>
            <span class="badge ${maturityGaps > 0 ? "badge-amber" : "badge-emerald"}">${maturityGaps} tier gap(s)</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Row 4: Continuous Measures Sparklines & Policy Gate / Framework Telemetry -->
    <div class="grid-12">
      <!-- SP 800-55 Measures with Live Sparklines -->
      <div class="card span-7">
        <div class="card-header">
          <div>
            <h2 class="card-title">Continuous Control Monitoring — NIST SP 800-55 Measures</h2>
            <p class="card-desc">Live metric trends against interim and final board targets</p>
          </div>
          <button class="btn btn-secondary btn-xs" data-nav="monitoring">Metric Store →</button>
        </div>
        <div class="card-body">
          <div class="measure-mini-grid">
            ${(data.measures_snapshot || [])
              .map(
                (m) => `
              <button class="measure-mini-card" data-nav="monitoring">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
                  <span class="mono muted" style="font-size:10.5px;">${esc(m.id)} · ${esc(m.platform_area)}</span>
                  ${statusBadge(m.status)}
                </div>
                <div class="measure-mini-name">${esc(m.name)}</div>
                <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:8px;margin-top:4px;">
                  <div>
                    <div class="measure-mini-val tnum">${m.current_value}<span class="measure-mini-unit">${esc(m.unit)}</span></div>
                    <div style="font-size:10.5px;color:#64748B;">Target ${m.target_direction === "lte" ? "≤" : "≥"} ${m.final_target}${esc(m.unit)}</div>
                  </div>
                  ${renderSparkline(m.history, m.status)}
                </div>
              </button>
            `
              )
              .join("")}
          </div>
        </div>
      </div>

      <!-- Policy Gate Mix + Regulatory Framework Coverage -->
      <div class="span-5 stack-16">
        <div class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Inline Policy Gate Enforcement Mix</h2>
              <p class="card-desc">${gs.total} recent evaluations · avg ${gs.avg_latency_ms}ms</p>
            </div>
            <button class="btn btn-soft-blue btn-xs" data-nav="policies">Simulator →</button>
          </div>
          <div class="card-body">
            <div class="stacked-bar" style="height:10px;margin-bottom:8px;">
              <span style="width:${gateAllowPct}%;background:#059669;" title="Allow: ${gs.allow}"></span>
              <span style="width:${gateWarnPct}%;background:#D97706;" title="Warn: ${gs.warn}"></span>
              <span style="width:${gateQuarPct}%;background:#7C3AED;" title="Quarantine: ${gs.quarantine}"></span>
              <span style="width:${gateBlockPct}%;background:#DC2626;" title="Block: ${gs.block}"></span>
            </div>
            <div style="display:flex;justify-content:space-between;font-size:11.5px;margin-bottom:10px;flex-wrap:wrap;gap:6px;">
              <span><i class="legend-dot" style="background:#059669;"></i>Allow <strong>${gs.allow}</strong></span>
              <span><i class="legend-dot" style="background:#D97706;"></i>Warn <strong>${gs.warn}</strong></span>
              <span><i class="legend-dot" style="background:#7C3AED;"></i>Quarantine <strong>${gs.quarantine}</strong></span>
              <span><i class="legend-dot" style="background:#DC2626;"></i>Block <strong>${gs.block}</strong></span>
            </div>
            <div style="border-top:1px solid #EDF2F7;padding-top:6px;">
              ${(data.recent_decisions || [])
                .slice(0, 3)
                .map(
                  (d) => `
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;padding:4px 0;border-bottom:1px solid #F8FAFC;">
                  <div style="min-width:0;">
                    <span class="mono" style="font-size:11.5px;font-weight:600;color:#0F172A;">${esc(d.object_asset)}</span>
                    <div style="font-size:11px;color:#64748B;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(d.enforcement_point)} · ${esc(d.policy_id)}</div>
                  </div>
                  ${statusBadge(d.outcome)}
                </div>
              `
                )
                .join("")}
            </div>
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Regulatory &amp; Standard Coverage Footprint</h2>
              <p class="card-desc">Controls mapped across active statutory &amp; industry frameworks</p>
            </div>
            <button class="btn btn-secondary btn-xs" data-nav="obligations">Register →</button>
          </div>
          <div class="card-body">
            <div class="framework-chip-grid">
              ${(data.framework_coverage || [])
                .slice(0, 8)
                .map(
                  (fw) => `
                <button class="framework-chip" data-nav="controls">
                  <span class="fw-name">${esc(fw.framework)}</span>
                  <span class="badge badge-blue tnum">${fw.control_count} ctl</span>
                </button>
              `
                )
                .join("")}
            </div>
          </div>
        </div>
      </div>
    </div>
  `;

  // Live 72h breach countdown ticker
  const clockEl = document.getElementById("home-breach-clock");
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

  // Interactive drill-down navigation
  container.querySelectorAll("[data-nav]").forEach((el) => {
    el.addEventListener("click", () => navigate(el.dataset.nav));
  });

  container.querySelectorAll("[data-open-area]").forEach((el) => {
    el.addEventListener("click", () => {
      state.selectedEdpArea = el.dataset.openArea;
      navigate("edp-areas");
    });
  });

  document.getElementById("home-btn-exec")?.addEventListener("click", () => navigate("executive"));
  document.getElementById("home-btn-uat")?.addEventListener("click", () => navigate("governance"));
  document.getElementById("home-btn-board")?.addEventListener("click", async () => {
    const res = await apiPost("/api/reports/board", {});
    toast(`Board Report ${res.id} generated and archived (${res.posture_score}% posture).`, "success");
    renderHome(container, navigate);
  });
}

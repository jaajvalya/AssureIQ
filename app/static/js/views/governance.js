/** M15 Platform Self-Governance (Hash-Chained Audit Log), INT-01..14, RACI & UAT-01..15 Suite. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDateTime, statusBadge } from "../core/formatters.js";
import { toast } from "../components/toast.js";

export async function renderGovernance(container) {
  const data = await apiGet("/api/governance");
  let tab = "uat";
  let uatRun = await apiPost("/api/uat/run", {});

  const draw = () => {
    const ch = data.chain_status;
    container.innerHTML = `
      <div class="page-header">
        <div class="page-title-wrap">
          <div class="page-eyebrow">Module M15 · FR-047..048, NFR-06, INT-01..14, RACI &amp; UAT-01..15</div>
          <h1 class="page-title">Platform Self-Governance, Integrations &amp; UAT Verification</h1>
          <p class="page-subtitle">Tamper-evident SHA-256 hash-chained audit trail of the compliance platform itself, live connector telemetry across 14 enterprise systems, Three Lines RACI, and automated verification of all 15 UAT scenarios.</p>
        </div>
        <div class="page-actions">
          <button class="btn btn-primary" id="btn-rerun-uat">Re-Run All 15 UAT Scenarios</button>
        </div>
      </div>

      <!-- Hash Chain Status Banner -->
      <div class="card" style="margin-bottom:10px;border-color:${ch.verified ? "#A7F3D0" : "#FECACA"};background:${ch.verified ? "#ECFDF5" : "#FEF2F2"};">
        <div class="card-body" style="display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;">
          <div style="color:${ch.verified ? "#065F46" : "#991B1B"};font-size:13px;">
            <strong>M15 Immutable Audit Trail (NFR-06):</strong> ${ch.verified ? "100% SHA-256 Hash-Chain Verified — Zero Tampering Detected" : "CHAIN INTEGRITY FAILURE"} · <strong>${ch.total_entries}</strong> append-only entries
          </div>
          <div class="mono" style="font-size:11.5px;color:#334155;">Head Hash: ${esc(ch.head_hash.slice(0, 28))}…</div>
        </div>
      </div>

      <div class="tabs">
        <button class="tab-btn ${tab === "uat" ? "active" : ""}" data-tab="uat">UAT Verification Suite (${uatRun.passed}/${uatRun.total} Pass)</button>
        <button class="tab-btn ${tab === "audit" ? "active" : ""}" data-tab="audit">Immutable Audit Log (${data.audit_log.length})</button>
        <button class="tab-btn ${tab === "integrations" ? "active" : ""}" data-tab="integrations">Enterprise Connectors (INT-01..14)</button>
        <button class="tab-btn ${tab === "raci" ? "active" : ""}" data-tab="raci">Three Lines RACI Matrix</button>
      </div>

      ${tab === "uat" ? `
        <div class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Live Automated UAT Verification (UAT-01..UAT-15)</h2>
              <p class="card-desc">Executes end-to-end backend checks against the live SQLite store, Policy Engine, Lineage DAG, SoD rules, and SP 800-55 recomputation</p>
            </div>
            <span class="badge badge-emerald tnum">${uatRun.passed} / ${uatRun.total} Scenarios Passed</span>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>UAT ID</th>
                  <th>Scenario</th>
                  <th>Covers</th>
                  <th>Result</th>
                  <th>Live Verification Evidence</th>
                </tr>
              </thead>
              <tbody>
                ${uatRun.results.map((r) => `
                  <tr>
                    <td class="mono text-blue" style="font-weight:700;">${esc(r.id)}</td>
                    <td><span class="cell-title">${esc(r.name)}</span></td>
                    <td class="mono">${esc(r.covers)}</td>
                    <td>${r.passed ? `<span class="badge badge-emerald">PASS</span>` : `<span class="badge badge-rose">FAIL</span>`}</td>
                    <td style="font-size:12.5px;">${esc(r.detail)}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>
      ` : tab === "audit" ? `
        <div class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Hash-Chained Platform Audit Log (FR-047 / NFR-06)</h2>
              <p class="card-desc">Every obligation amendment, approval, gate decision, SoD block, and read-only enforcement is cryptographically chained</p>
            </div>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Seq</th>
                  <th>Timestamp</th>
                  <th>Actor &amp; Role</th>
                  <th>Action</th>
                  <th>Target Object</th>
                  <th>Entry SHA-256</th>
                </tr>
              </thead>
              <tbody>
                ${data.audit_log.map((l) => `
                  <tr>
                    <td class="mono">#${l.seq}</td>
                    <td style="white-space:nowrap;">${fmtDateTime(l.timestamp)}</td>
                    <td><strong>${esc(l.actor)}</strong><span class="cell-sub">${esc(l.actor_role)}</span></td>
                    <td><span class="badge ${l.action.includes("BLOCKED") || l.action.includes("SOD") ? "badge-rose" : "badge-blue"} mono">${esc(l.action)}</span></td>
                    <td class="mono">${esc(l.object_type)}:${esc(l.object_id)}</td>
                    <td class="mono" style="font-size:11px;" title="${esc(l.entry_hash)}">${esc(l.entry_hash.slice(0, 20))}…</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>
      ` : tab === "integrations" ? `
        <div class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Enterprise Data Platform &amp; Security Integrations (INT-01..INT-14)</h2>
              <p class="card-desc">Bi-directional catalog, orchestration, CI/CD, SIEM, IAM, privacy, GRC, GenAI gateway, and WORM object storage connectors</p>
            </div>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>ID &amp; System</th>
                  <th>Data / Compliance Purpose</th>
                  <th>Interface</th>
                  <th>Events (24h)</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                ${data.integrations.map((i) => `
                  <tr>
                    <td><span class="mono text-blue" style="font-weight:700;">${esc(i.id)}</span><span class="cell-title">${esc(i.system_name)}</span></td>
                    <td style="max-width:340px;">${esc(i.purpose)}</td>
                    <td><span class="badge badge-slate">${esc(i.interface_type)}</span></td>
                    <td class="tnum"><strong>${i.events_24h.toLocaleString()}</strong><span class="cell-sub">Sync ${fmtDateTime(i.last_sync_at)}</span></td>
                    <td>${statusBadge(i.status)}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>
      ` : `
        <div class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Three Lines Governance RACI Matrix</h2>
              <p class="card-desc">Accountable (A), Responsible (R), Consulted (C), Informed (I) across governing body, 1st line, 2nd line, DPO, and independent 3rd line</p>
            </div>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Activity</th>
                  <th>Board</th>
                  <th>Exec / CDO</th>
                  <th>Data Owner</th>
                  <th>Steward</th>
                  <th>Engineer</th>
                  <th>2nd Line</th>
                  <th>DPO</th>
                  <th>Security</th>
                  <th>Internal Audit</th>
                </tr>
              </thead>
              <tbody>
                ${data.raci.map((r) => `
                  <tr>
                    <td><span class="cell-title">${esc(r.activity)}</span></td>
                    ${["Board","Exec/CDO","Data Owner","Steward","Engineer","2nd Line","DPO","Security","Internal Audit"].map((col) => {
                      const val = r[col];
                      const cls = val.includes("A") ? "badge-blue" : val === "R" ? "badge-emerald" : val === "C" ? "badge-amber" : "badge-slate";
                      return `<td><span class="badge ${cls}">${esc(val)}</span></td>`;
                    }).join("")}
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>
      `}
    `;

    container.querySelectorAll("[data-tab]").forEach((b) => {
      b.addEventListener("click", () => { tab = b.dataset.tab; draw(); });
    });

    document.getElementById("btn-rerun-uat")?.addEventListener("click", async () => {
      uatRun = await apiPost("/api/uat/run", {});
      toast(`UAT Verification Suite executed: ${uatRun.passed}/${uatRun.total} scenarios passed.`, "success");
      tab = "uat";
      draw();
    });
  };

  draw();
}

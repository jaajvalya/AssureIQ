/** M15 Platform Self-Governance (Hash-Chained Audit Log), RACI & UAT-01..15 Suite. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDateTime } from "../core/formatters.js";
import { toast } from "../components/toast.js";

const RACI_COLUMNS = [
  ["first_line", "1st Line"],
  ["second_line", "2nd Line"],
  ["third_line", "3rd Line (Audit)"],
  ["exec", "Executive"],
];

export async function renderGovernance(container) {
  const data = await apiGet("/api/governance");
  let tab = "audit";
  let uatRun = null; // Filled when someone runs the checks; opening the page must not run them.

  const draw = () => {
    const ch = data.chain_status;
    container.innerHTML = `
      <div class="page-header">
        <div class="page-title-wrap">
          <div class="page-eyebrow">Module M15 · FR-047..048, NFR-06, RACI &amp; UAT-01..15</div>
          <h1 class="page-title">Audit Trail, RACI &amp; UAT Verification</h1>
          <p class="page-subtitle">Tamper-evident SHA-256 hash-chained audit trail of the platform itself, Three Lines RACI, and automated checks of all 15 UAT scenarios.</p>
        </div>
        <div class="page-actions">
          <button class="btn btn-primary" id="btn-rerun-uat">Run All 15 UAT Scenarios</button>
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
        <button class="tab-btn ${tab === "uat" ? "active" : ""}" data-tab="uat">UAT Verification Suite${uatRun ? ` (${uatRun.passed}/${uatRun.total} Pass)` : ""}</button>
        <button class="tab-btn ${tab === "audit" ? "active" : ""}" data-tab="audit">Immutable Audit Log (${data.audit_log.length})</button>
        <button class="tab-btn ${tab === "raci" ? "active" : ""}" data-tab="raci">Three Lines RACI Matrix</button>
      </div>

      ${tab === "uat" ? `
        <div class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Live Automated UAT Verification (UAT-01..UAT-15)</h2>
              <p class="card-desc">Executes end-to-end backend checks against the live SQLite store, Policy Engine, Lineage DAG, SoD rules, and SP 800-55 recomputation</p>
            </div>
            ${uatRun ? `<span class="badge ${uatRun.failed ? "badge-rose" : "badge-emerald"} tnum">${uatRun.passed} / ${uatRun.total} Scenarios Passed</span>` : ""}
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
                ${!uatRun ? `<tr><td colspan="5" class="muted">Not run yet. The checks use the sample data.</td></tr>` : uatRun.results.map((r) => `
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
      ` : `
        <div class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Three Lines Governance RACI Matrix</h2>
              <p class="card-desc">Accountable (A), Responsible (R), Consulted (C), Informed (I) across the three lines and executive management</p>
            </div>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Activity</th>
                  ${RACI_COLUMNS.map(([, label]) => `<th>${label}</th>`).join("")}
                </tr>
              </thead>
              <tbody>
                ${data.raci.map((r) => `
                  <tr>
                    <td><span class="cell-title">${esc(r.activity)}</span></td>
                    ${RACI_COLUMNS.map(([key]) => {
                      const val = r[key];
                      const cls = /\bA\b/.test(val) ? "badge-blue" : val.startsWith("R") ? "badge-emerald" : val === "C" ? "badge-amber" : "badge-slate";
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
      toast(`UAT Verification Suite executed: ${uatRun.passed}/${uatRun.total} scenarios passed.`, uatRun.failed ? "error" : "success");
      tab = "uat";
      draw();
    });
  };

  draw();
}

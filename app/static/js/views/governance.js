/** M15 Platform Self-Governance: the hash-chained audit trail. */
import { apiGet } from "../core/api.js";
import { esc, fmtDateTime } from "../core/formatters.js";

export async function renderGovernance(container) {
  const data = await apiGet("/api/governance");
  const ch = data.chain_status;

  container.innerHTML = `
    <div class="page-header">
      <div class="page-title-wrap">
        <div class="page-eyebrow">Module M15 · FR-047..048, NFR-06</div>
        <h1 class="page-title">Audit Trail</h1>
        <p class="page-subtitle">Tamper-evident record of every change, approval and blocked action on this platform.</p>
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

    <div class="card">
      <div class="card-header">
        <div>
          <h2 class="card-title">Hash-Chained Platform Audit Log (FR-047 / NFR-06)</h2>
          <p class="card-desc">Every obligation amendment, approval, gate decision, SoD block, and read-only enforcement is cryptographically chained${ch.total_entries > data.audit_log.length ? `. Showing the latest ${data.audit_log.length}.` : ""}</p>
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
  `;
}

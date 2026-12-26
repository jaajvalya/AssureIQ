/** M07 Tamper-Evident SHA-256 Evidence Repository. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDateTime, statusBadge } from "../core/formatters.js";
import { closeModal, openModal } from "../components/modal.js";
import { toast } from "../components/toast.js";

export async function renderEvidence(container) {
  const data = await apiGet("/api/evidence");

  container.innerHTML = `
    <div class="page-header">
      <div class="page-title-wrap">
        <div class="page-eyebrow">Module M07 · FR-026..FR-029 · WORM Storage, SHA-256 Hashing &amp; Retention</div>
        <h1 class="page-title">Tamper-Evident Evidence Repository</h1>
        <p class="page-subtitle">Immutable, SHA-256 hashed proof linked to controls, obligations, periods, and EDP assets - enforcing statutory retention (minimum 180 days for EU AI Act deployers) and stale evidence detection.</p>
      </div>
      <div class="page-actions">
        <button class="btn btn-primary" id="btn-add-evd">+ Record Evidence</button>
      </div>
    </div>

    ${data.stale_count > 0 ? `
      <div class="card" style="margin-bottom:10px;border-color:#FDE68A;background:#FFFBEB;">
        <div class="card-body" style="display:flex;align-items:center;justify-content:space-between;gap:12px;">
          <div style="color:#92400E;font-size:13px;">
            <strong>Stale Evidence Alert (FR-029):</strong> ${data.stale_count} evidence record(s) have exceeded their control freshness cycle and require re-collection before the next audit window.
          </div>
          <span class="badge badge-amber">${data.stale_count} Stale</span>
        </div>
      </div>
    ` : ""}

    <div class="card">
      <div class="card-header">
        <div>
          <h2 class="card-title">Evidence Ledger (${data.evidence.length} Records)</h2>
          <p class="card-desc">Click <strong>Verify SHA-256</strong> on any record to run live cryptographic tamper detection (FR-027)</p>
        </div>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Evidence &amp; Control</th>
              <th>Type &amp; Period</th>
              <th>SHA-256 Digest</th>
              <th>Collector &amp; Retention</th>
              <th>Status</th>
              <th>Integrity</th>
            </tr>
          </thead>
          <tbody>
            ${data.evidence.map((e) => `
              <tr>
                <td style="max-width:300px;">
                  <span class="mono text-blue" style="font-weight:700;">${esc(e.id)}</span>
                  <span class="cell-title">${esc(e.title)}</span>
                  <span class="cell-sub mono">${esc(e.control_id)} · Assets: ${esc(e.asset_refs)}</span>
                </td>
                <td>
                  <span class="badge badge-slate">${esc(e.evidence_type)}</span>
                  <span class="cell-sub">${esc(e.period)} · ${esc(e.obligation_ids)}</span>
                </td>
                <td class="mono" style="font-size:11px;color:#334155;" title="${esc(e.sha256_hash)}">
                  ${esc(e.sha256_hash.slice(0, 18))}…
                </td>
                <td style="font-size:12px;">
                  <div>${esc(e.collector)}</div>
                  <span class="cell-sub">${fmtDateTime(e.collected_at)} · Retain ${e.retention_days}d</span>
                </td>
                <td>${statusBadge(e.status)}</td>
                <td>
                  <button class="btn btn-soft-blue btn-xs" data-verify-evd="${esc(e.id)}">Verify SHA-256</button>
                </td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;

  container.querySelectorAll("[data-verify-evd]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = btn.dataset.verifyEvd;
      const res = await apiPost(`/api/evidence/${id}/verify`, {});
      toast(
        res.intact
          ? `Cryptographic Integrity Verified for ${id}: SHA-256 (${res.computed_hash.slice(0, 16)}...) matches immutable store.`
          : `TAMPER DETECTED on ${id}! Stored hash does not match payload.`,
        res.intact ? "success" : "error"
      );
    });
  });

  document.getElementById("btn-add-evd")?.addEventListener("click", () => {
    openModal({
      title: "Record Tamper-Evident Evidence (FR-026..028)",
      bodyHtml: `
        <div class="form-grid">
          <div class="form-field full"><label>Evidence Title</label><input class="input" id="ev-title" placeholder="e.g., Q4 High-Risk AI Dataset Bias Re-Examination Sign-Off" /></div>
          <div class="form-field"><label>Linked Control</label><select class="select" id="ev-ctl">${data.controls.map((c) => `<option value="${esc(c.id)}">${esc(c.id)} - ${esc(c.title.slice(0, 38))}</option>`).join("")}</select></div>
          <div class="form-field"><label>Evidence Type</label><select class="select" id="ev-type"><option>Attestation</option><option>Config Scan</option><option>Automated Test Output</option><option>Bias Audit Report</option><option>Deletion Job Log</option></select></div>
          <div class="form-field"><label>Retention Days (min 180d EU AI Act)</label><input class="input" type="number" id="ev-ret" value="365" min="180" /></div>
          <div class="form-field"><label>Asset References</label><input class="input" id="ev-assets" value="AST-003" /></div>
          <div class="form-field full"><label>Evidence Payload / Structured Proof</label><textarea class="textarea mono" id="ev-payload">{"verified": true, "notes": "Control operating effectively"}</textarea></div>
        </div>
      `,
      footerHtml: `<button class="btn btn-secondary" id="ev-cancel">Cancel</button><button class="btn btn-primary" id="ev-save">Hash &amp; Commit to WORM Store</button>`,
      onMount: () => {
        document.getElementById("ev-cancel").onclick = closeModal;
        document.getElementById("ev-save").onclick = async () => {
          const res = await apiPost("/api/evidence", {
            title: document.getElementById("ev-title").value,
            control_id: document.getElementById("ev-ctl").value,
            evidence_type: document.getElementById("ev-type").value,
            retention_days: Number(document.getElementById("ev-ret").value),
            asset_refs: document.getElementById("ev-assets").value,
            payload_content: document.getElementById("ev-payload").value,
          });
          closeModal();
          toast(`Evidence ${res.id} hashed (SHA-256 ${res.sha256_hash.slice(0, 14)}...) and locked.`, "success");
          renderEvidence(container);
        };
      },
    });
  });
}

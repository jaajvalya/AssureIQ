/** M08 Exceptions & Waivers with Delegated Authority Matrix & SoD Enforcement. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDate, statusBadge } from "../core/formatters.js";
import { closeModal, openModal } from "../components/modal.js";
import { toast } from "../components/toast.js";

export async function renderExceptions(container) {
  const data = await apiGet("/api/exceptions");

  container.innerHTML = `
    <div class="page-header">
      <div class="page-title-wrap">
        <div class="page-eyebrow">Module M08 · FR-030..FR-032, FR-048 · Risk-Routed Approval &amp; Auto-Expiry</div>
        <h1 class="page-title">Exceptions, Waivers &amp; Risk Acceptance</h1>
        <p class="page-subtitle">Time-bound policy waivers with compensating controls, delegated authority routing, automatic expiry revocation, and strict Segregation of Duties (requesters cannot approve their own exceptions).</p>
      </div>
      <div class="page-actions">
        <button class="btn btn-primary" id="btn-req-exc">+ Request Exception</button>
      </div>
    </div>

    <div class="card" style="margin-bottom:10px;border-color:#BFDBFE;background:#EFF6FF;">
      <div class="card-body" style="font-size:12.5px;color:#1E3A8A;">
        <strong>Live Segregation of Duties Demo (UAT-12):</strong> Try switching the top-right persona to <strong>Priya Nair (1st Line Data Owner)</strong> and clicking <em>Approve</em> on <span class="mono">EXC-002</span> (which Priya requested). The backend actively blocks self-approval (<span class="mono">403 SOD_VIOLATION</span>) and records the attempt in the immutable audit log. Switch to <strong>Elena Vance (Executive / CDO)</strong> to approve high-risk exceptions per the Delegated Authority Matrix.
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <div>
          <h2 class="card-title">Exceptions Register (RPT-06 · ${data.exceptions.length} Records)</h2>
          <p class="card-desc">Approved unexpired waivers are honoured live by Policy-as-Code (M03); expired waivers automatically re-apply gate blocks</p>
        </div>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Exception &amp; Scope</th>
              <th>Control / Policy</th>
              <th>Compensating Controls</th>
              <th>Risk &amp; Routing</th>
              <th>Expiry &amp; Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            ${data.exceptions.map((ex) => `
              <tr>
                <td style="max-width:260px;">
                  <span class="mono text-blue" style="font-weight:700;">${esc(ex.id)}</span>
                  <span class="cell-title">${esc(ex.scope)}</span>
                  <span class="cell-sub">${esc(ex.justification)}</span>
                </td>
                <td class="mono">
                  <div>${esc(ex.control_id)}</div>
                  <span class="cell-sub">${esc(ex.policy_id || "—")}</span>
                </td>
                <td style="max-width:230px;font-size:12.5px;">${esc(ex.compensating_controls)}</td>
                <td>
                  <div>${statusBadge(ex.residual_risk)}</div>
                  <span class="cell-sub">Req: <strong>${esc(ex.requested_by)}</strong></span>
                  <span class="cell-sub">Authority: ${esc(ex.required_approver_role)}</span>
                </td>
                <td>
                  <div>${fmtDate(ex.expiry_date)}</div>
                  <div style="margin-top:4px;">${statusBadge(ex.status)}</div>
                  ${ex.approver ? `<span class="cell-sub">By ${esc(ex.approver)}</span>` : ""}
                </td>
                <td>
                  <div style="display:flex;flex-direction:column;gap:5px;">
                    ${ex.status === "pending" ? `
                      <button class="btn btn-emerald-soft btn-xs" data-exc-dec="${esc(ex.id)}" data-val="approved">Approve</button>
                      <button class="btn btn-danger-soft btn-xs" data-exc-dec="${esc(ex.id)}" data-val="rejected">Reject</button>
                    ` : ""}
                    ${ex.status === "approved" ? `
                      <button class="btn btn-danger-soft btn-xs" data-exc-dec="${esc(ex.id)}" data-val="revoked">Revoke Waiver</button>
                    ` : ""}
                  </div>
                </td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;

  container.querySelectorAll("[data-exc-dec]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = btn.dataset.excDec;
      const decision = btn.dataset.val;
      const res = await apiPost(`/api/exceptions/${id}/decision`, { decision });
      toast(`Exception ${id} marked ${res.status.toUpperCase()} by ${res.approver}.`, "success");
      renderExceptions(container);
    });
  });

  document.getElementById("btn-req-exc")?.addEventListener("click", () => {
    const defaultExp = new Date(Date.now() + 21 * 86400000).toISOString().slice(0, 10);
    openModal({
      title: "Request Time-Bound Exception / Waiver (FR-030)",
      bodyHtml: `
        <div class="form-grid">
          <div class="form-field"><label>Control</label><select class="select" id="ex-ctl">${data.controls.map((c) => `<option value="${esc(c.id)}">${esc(c.id)} — ${esc(c.title.slice(0, 34))}</option>`).join("")}</select></div>
          <div class="form-field"><label>Linked Policy (for M03 Waiver Honour)</label><select class="select" id="ex-pol"><option value="">— Optional —</option>${data.policies.map((p) => `<option value="${esc(p.id)}">${esc(p.id)} — ${esc(p.name.slice(0, 34))}</option>`).join("")}</select></div>
          <div class="form-field full"><label>Scope (Asset &amp; Purpose)</label><input class="input" id="ex-scope" placeholder="e.g., customer_profiles_curated — temporary purpose 'audit_analytics'" /></div>
          <div class="form-field"><label>Residual Risk Level</label><select class="select" id="ex-risk"><option value="low">Low (2nd Line Approval)</option><option value="medium" selected>Medium (2nd Line Approval)</option><option value="high">High (Executive / CDO Approval)</option><option value="critical">Critical (Executive / CDO Approval)</option></select></div>
          <div class="form-field"><label>Mandatory Expiry Date</label><input class="input" type="date" id="ex-exp" value="${defaultExp}" /></div>
          <div class="form-field full"><label>Business Justification</label><textarea class="textarea" id="ex-just" placeholder="Why is a temporary exception required?"></textarea></div>
          <div class="form-field full"><label>Compensating Controls</label><input class="input" id="ex-comp" placeholder="e.g., Row-level anonymisation + isolated workspace + weekly audit" /></div>
        </div>
      `,
      footerHtml: `<button class="btn btn-secondary" id="ex-cancel">Cancel</button><button class="btn btn-primary" id="ex-save">Submit for Delegated Approval</button>`,
      onMount: () => {
        document.getElementById("ex-cancel").onclick = closeModal;
        document.getElementById("ex-save").onclick = async () => {
          const res = await apiPost("/api/exceptions", {
            control_id: document.getElementById("ex-ctl").value,
            policy_id: document.getElementById("ex-pol").value,
            scope: document.getElementById("ex-scope").value,
            residual_risk: document.getElementById("ex-risk").value,
            expiry_date: document.getElementById("ex-exp").value,
            justification: document.getElementById("ex-just").value,
            compensating_controls: document.getElementById("ex-comp").value,
          });
          closeModal();
          toast(`Exception ${res.id} submitted and routed to ${res.required_approver_role} authority.`, "success");
          renderExceptions(container);
        };
      },
    });
  });
}

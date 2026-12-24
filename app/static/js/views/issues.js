/** M09 Issues, Deficiencies, Corrective Action Plans & Mandatory Retest-Before-Close. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDate, statusBadge } from "../core/formatters.js";
import { closeModal, openModal } from "../components/modal.js";
import { toast } from "../components/toast.js";

export async function renderIssues(container) {
  const data = await apiGet("/api/issues");

  container.innerHTML = `
    <div class="page-header">
      <div class="page-title-wrap">
        <div class="page-eyebrow">Module M09 · FR-033..FR-035 · COSO P17, ISO 42001 10.2 &amp; GIAS 15.2</div>
        <h1 class="page-title">Issues, Deficiencies &amp; Remediation</h1>
        <p class="page-subtitle">Track deficiencies from CCM, periodic tests, discovery scans, and maturity gaps through corrective action plans—enforcing mandatory independent retest evidence prior to closure.</p>
      </div>
      <div class="page-actions">
        <button class="btn btn-primary" id="btn-new-issue">+ Log Issue / Deficiency</button>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <div>
          <h2 class="card-title">Remediation Backlog (RPT-07 · ${data.issues.length} Issues)</h2>
          <p class="card-desc">Issues cannot close without retest evidence confirming fix (FR-034) and independent reviewer sign-off (FR-048 SoD)</p>
        </div>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Issue &amp; Source</th>
              <th>Area / Severity</th>
              <th>Owner &amp; Due Date</th>
              <th>Corrective Action Plan</th>
              <th>Status &amp; Retest</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            ${data.issues.map((i) => `
              <tr>
                <td style="max-width:260px;">
                  <span class="mono text-blue" style="font-weight:700;">${esc(i.id)}</span>
                  ${i.control_id ? `<span class="mono muted">· ${esc(i.control_id)}</span>` : ""}
                  <span class="cell-title">${esc(i.title)}</span>
                  <span class="cell-sub">Source: ${esc(i.source)}</span>
                </td>
                <td>
                  <span class="badge badge-slate">${esc(i.platform_area)}</span>
                  <div style="margin-top:5px;">${statusBadge(i.severity)}</div>
                </td>
                <td>
                  <div><strong>${esc(i.owner)}</strong></div>
                  <div style="font-size:12px;margin-top:2px;">Due: ${i.due_date ? fmtDate(i.due_date) : "not set"}</div>
                  ${i.is_overdue ? `<span class="badge badge-rose" style="margin-top:4px;">Overdue</span>` : ""}
                  ${i.escalated ? `<span class="badge badge-amber" style="margin-top:4px;">Escalated</span>` : ""}
                </td>
                <td style="max-width:280px;font-size:12.5px;">${esc(i.action_plan)}</td>
                <td>
                  <div>${statusBadge(i.status)}</div>
                  ${i.retest_passed
                    ? `<span class="cell-sub text-emerald">Retest Verified (${esc(i.retest_evidence_id)}) by ${esc(i.retested_by)}</span>`
                    : `<span class="cell-sub">Retest pending</span>`}
                </td>
                <td>
                  <div style="display:flex;flex-direction:column;gap:5px;">
                    ${i.status !== "closed" ? `
                      <button class="btn btn-emerald-soft btn-xs" data-close-iss="${esc(i.id)}" data-iss-title="${esc(i.title)}">Verify Retest &amp; Close</button>
                      ${!i.escalated ? `<button class="btn btn-secondary btn-xs" data-esc-iss="${esc(i.id)}">Escalate</button>` : ""}
                    ` : `<span class="muted" style="font-size:12px;">Closed</span>`}
                  </div>
                </td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;

  container.querySelectorAll("[data-esc-iss]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = btn.dataset.escIss;
      await apiPost(`/api/issues/${id}/escalate`, {});
      toast(`Issue ${id} escalated to Executive / CDO authority level (FR-035).`, "warning");
      renderIssues(container);
    });
  });

  container.querySelectorAll("[data-close-iss]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.dataset.closeIss;
      const title = btn.dataset.issTitle;
      openModal({
        title: `Verify Retest & Close ${id} (FR-034 / UAT-09)`,
        bodyHtml: `
          <p style="margin-top:0;font-size:13px;"><strong>${esc(title)}</strong></p>
          <p class="muted" style="font-size:12.5px;">Closing an issue requires linked retest evidence confirming remediation passed AND independent review (issue owners cannot self-close per FR-048).</p>
          <div class="form-grid">
            <div class="form-field full">
              <label>Retest Evidence Reference (M07)</label>
              <select class="select" id="cl-evd">
                ${data.evidence.map((e) => `<option value="${esc(e.id)}">${esc(e.id)} — ${esc(e.title)}</option>`).join("")}
              </select>
            </div>
            <div class="form-field full">
              <label style="display:flex;align-items:center;gap:8px;cursor:pointer;">
                <input type="checkbox" id="cl-pass" checked />
                <span>I confirm independent retest passed and control operates effectively</span>
              </label>
            </div>
          </div>
        `,
        footerHtml: `<button class="btn btn-secondary" id="cl-cancel">Cancel</button><button class="btn btn-primary" id="cl-submit">Confirm Retest &amp; Close Issue</button>`,
        onMount: () => {
          document.getElementById("cl-cancel").onclick = closeModal;
          document.getElementById("cl-submit").onclick = async () => {
            const res = await apiPost(`/api/issues/${id}/close`, {
              retest_evidence_id: document.getElementById("cl-evd").value,
              retest_passed: document.getElementById("cl-pass").checked,
            });
            closeModal();
            toast(`Issue ${id} verified and closed by ${res.retested_by}.`, "success");
            renderIssues(container);
          };
        },
      });
    });
  });

  document.getElementById("btn-new-issue")?.addEventListener("click", () => {
    const due = new Date(Date.now() + 14 * 86400000).toISOString().slice(0, 10);
    openModal({
      title: "Log Compliance Issue / Deficiency (FR-033)",
      bodyHtml: `
        <div class="form-grid">
          <div class="form-field full"><label>Issue Title</label><input class="input" id="ni-title" placeholder="e.g., Missing RoPA linkage on new analytics mart" /></div>
          <div class="form-field"><label>Control</label><select class="select" id="ni-ctl"><option value="">— Optional —</option>${data.controls.map((c) => `<option value="${esc(c.id)}">${esc(c.id)} — ${esc(c.title.slice(0, 32))}</option>`).join("")}</select></div>
          <div class="form-field"><label>EDP Area</label><select class="select" id="ni-area">${["A01","A02","A03","A04","A05","A06","A07","A08","A09","A10"].map((a) => `<option value="${a}">${a}</option>`).join("")}</select></div>
          <div class="form-field"><label>Severity</label><select class="select" id="ni-sev"><option value="critical">Critical</option><option value="high" selected>High</option><option value="medium">Medium</option><option value="low">Low</option></select></div>
          <div class="form-field"><label>Owner</label><input class="input" id="ni-owner" value="Priya Nair" /></div>
          <div class="form-field"><label>Due Date</label><input class="input" type="date" id="ni-due" value="${due}" /></div>
          <div class="form-field full"><label>Corrective Action Plan</label><textarea class="textarea" id="ni-plan" placeholder="Define concrete remediation steps..."></textarea></div>
        </div>
      `,
      footerHtml: `<button class="btn btn-secondary" id="ni-cancel">Cancel</button><button class="btn btn-primary" id="ni-save">Log Issue</button>`,
      onMount: () => {
        document.getElementById("ni-cancel").onclick = closeModal;
        document.getElementById("ni-save").onclick = async () => {
          const res = await apiPost("/api/issues", {
            title: document.getElementById("ni-title").value,
            control_id: document.getElementById("ni-ctl").value,
            platform_area: document.getElementById("ni-area").value,
            severity: document.getElementById("ni-sev").value,
            owner: document.getElementById("ni-owner").value,
            due_date: document.getElementById("ni-due").value,
            action_plan: document.getElementById("ni-plan").value,
          });
          closeModal();
          toast(`Issue ${res.id} logged and assigned.`, "success");
          renderIssues(container);
        };
      },
    });
  });
}

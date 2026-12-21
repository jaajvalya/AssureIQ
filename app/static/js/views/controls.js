/** M02 Control Library, Many-to-Many Obligation Mapping & Approval Workflow. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, statusBadge } from "../core/formatters.js";
import { closeModal, openModal } from "../components/modal.js";
import { toast } from "../components/toast.js";

export async function renderControls(container) {
  const data = await apiGet("/api/controls");

  container.innerHTML = `
    <div class="page-header">
      <div class="page-title-wrap">
        <div class="page-eyebrow">Module M02 · FR-006..FR-009 · Unified Control Library &amp; RPT-02 Coverage</div>
        <h1 class="page-title">Control Library &amp; Obligation Mapping</h1>
        <p class="page-subtitle">Test once, comply many. Manage preventive and detective controls mapped many-to-many to obligations and framework clauses, with 2nd-line approval gating.</p>
      </div>
      <div class="page-actions">
        <button class="btn btn-primary" id="btn-new-ctl">+ Define Control</button>
      </div>
    </div>

    <!-- Coverage Gap Summary Strip (FR-007 / RPT-02) -->
    <div class="grid-2" style="margin-bottom:18px;">
      <div class="card">
        <div class="card-body" style="display:flex;justify-content:space-between;align-items:center;gap:12px;">
          <div>
            <div style="font-size:12px;font-weight:600;color:#64748B;">Unmapped Obligations (Coverage Gaps)</div>
            <div style="font-size:13.5px;font-weight:600;color:#0F172A;margin-top:4px;">
              ${data.unmapped_obligations.length
                ? data.unmapped_obligations.map((o) => `<span class="badge badge-rose mono" style="margin-right:6px;">${esc(o.id)}</span> ${esc(o.title)}`).join("<br/>")
                : `<span class="text-emerald">100% of active obligations mapped to controls</span>`}
            </div>
          </div>
          <span class="badge ${data.unmapped_obligations.length ? "badge-rose" : "badge-emerald"} tnum">${data.unmapped_obligations.length} gap(s)</span>
        </div>
      </div>

      <div class="card">
        <div class="card-body" style="display:flex;justify-content:space-between;align-items:center;gap:12px;">
          <div>
            <div style="font-size:12px;font-weight:600;color:#64748B;">Orphan Controls (No Mapped Obligation)</div>
            <div style="font-size:13.5px;font-weight:600;color:#0F172A;margin-top:4px;">
              ${data.orphan_controls.length
                ? data.orphan_controls.map((id) => `<span class="badge badge-amber mono" style="margin-right:6px;">${esc(id)}</span>`).join("")
                : `<span class="text-emerald">Zero orphan controls</span>`}
            </div>
          </div>
          <span class="badge ${data.orphan_controls.length ? "badge-amber" : "badge-emerald"} tnum">${data.orphan_controls.length} orphan</span>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <div>
          <h2 class="card-title">Unified Control Framework (${data.controls.length} Controls)</h2>
          <p class="card-desc">Controls flagged 'Review Required' or 'Pending Approval' require 2nd Line Compliance sign-off (FR-009)</p>
        </div>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Control &amp; Objective</th>
              <th>Area / Nature</th>
              <th>Mapped Obligations &amp; Frameworks</th>
              <th>Owner &amp; Freq</th>
              <th>Status &amp; Health</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            ${data.controls.map((c) => `
              <tr>
                <td style="max-width:300px;">
                  <span class="mono text-blue" style="font-weight:700;">${esc(c.id)}</span>
                  <span class="mono muted">v${esc(c.version)}</span>
                  <span class="cell-title">${esc(c.title)}</span>
                  <span class="cell-sub">${esc(c.objective)}</span>
                </td>
                <td>
                  <span class="badge badge-slate">${esc(c.platform_area)}</span>
                  <div style="margin-top:5px;font-size:12px;text-transform:capitalize;">${esc(c.nature)} · <strong>${esc(c.automation_level)}</strong></div>
                </td>
                <td style="max-width:250px;">
                  <div style="margin-bottom:4px;">
                    ${c.mapped_obligations.length
                      ? c.mapped_obligations.map((m) => `<span class="badge badge-blue mono" style="margin:0 4px 4px 0;" title="${esc(m.obligation_title)}">${esc(m.obligation_id)}</span>`).join("")
                      : `<span class="badge badge-amber">Orphan Control</span>`}
                  </div>
                  ${c.framework_refs.map((r) => `<div style="font-size:11px;color:#64748B;">${esc(r.framework)} · ${esc(r.clause_id)}</div>`).join("")}
                </td>
                <td>
                  <div>${esc(c.owner)}</div>
                  <span class="cell-sub">${esc(c.frequency)} · ${c.evidence_count} evidence</span>
                </td>
                <td>
                  <div style="margin-bottom:5px;">${statusBadge(c.status)}</div>
                  <div>${statusBadge(c.effectiveness)}</div>
                </td>
                <td>
                  <div style="display:flex;flex-direction:column;gap:5px;">
                    <button class="btn btn-secondary btn-xs" data-map-ctl="${esc(c.id)}">+ Map Obligation</button>
                    ${c.status !== "active" ? `<button class="btn btn-emerald-soft btn-xs" data-approve-ctl="${esc(c.id)}">Approve (2nd Line)</button>` : ""}
                  </div>
                </td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;

  // Approve control (FR-009)
  container.querySelectorAll("[data-approve-ctl]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const cid = btn.dataset.approveCtl;
      const res = await apiPost(`/api/controls/${cid}/approve`, {});
      toast(`Control ${cid} approved by ${res.approved_by} and activated.`, "success");
      renderControls(container);
    });
  });

  // Map control to obligation (FR-007)
  container.querySelectorAll("[data-map-ctl]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const cid = btn.dataset.mapCtl;
      openModal({
        title: `Map Obligation to ${cid} (FR-007)`,
        bodyHtml: `
          <div class="form-grid">
            <div class="form-field full">
              <label>Select Obligation</label>
              <select class="select" id="map-obl-id">
                ${data.all_obligations.map((o) => `<option value="${esc(o.id)}">${esc(o.id)} — ${esc(o.title)}</option>`).join("")}
              </select>
            </div>
            <div class="form-field">
              <label>Coverage Level</label>
              <select class="select" id="map-cov"><option value="full">Full Coverage</option><option value="partial">Partial Coverage</option></select>
            </div>
            <div class="form-field">
              <label>Rationale</label>
              <input class="input" id="map-rat" value="Control satisfies statutory requirement" />
            </div>
          </div>
        `,
        footerHtml: `<button class="btn btn-secondary" id="map-cancel">Cancel</button><button class="btn btn-primary" id="map-save">Save Mapping</button>`,
        onMount: () => {
          document.getElementById("map-cancel").onclick = closeModal;
          document.getElementById("map-save").onclick = async () => {
            await apiPost("/api/controls/map", {
              control_id: cid,
              obligation_id: document.getElementById("map-obl-id").value,
              coverage: document.getElementById("map-cov").value,
              rationale: document.getElementById("map-rat").value,
            });
            closeModal();
            toast(`Mapped ${cid} successfully.`, "success");
            renderControls(container);
          };
        },
      });
    });
  });

  // Define new control modal (FR-006)
  document.getElementById("btn-new-ctl")?.addEventListener("click", () => {
    openModal({
      title: "Define New Control (FR-006)",
      bodyHtml: `
        <div class="form-grid">
          <div class="form-field full"><label>Control Title</label><input class="input" id="nc-title" placeholder="e.g., Synthetic AI Output Watermark Verification" /></div>
          <div class="form-field full"><label>Control Objective</label><textarea class="textarea" id="nc-obj" placeholder="Describe what this control prevents or detects..."></textarea></div>
          <div class="form-field"><label>Nature</label><select class="select" id="nc-nat"><option value="preventive">Preventive</option><option value="detective">Detective</option><option value="corrective">Corrective</option><option value="directive">Directive</option></select></div>
          <div class="form-field"><label>Automation Level</label><select class="select" id="nc-auto"><option value="automated">Automated</option><option value="semi-automated">Semi-Automated</option><option value="manual">Manual</option></select></div>
          <div class="form-field"><label>EDP Area</label><select class="select" id="nc-area">${["A01","A02","A03","A04","A05","A06","A07","A08","A09","A10"].map(a=>`<option value="${a}">${a}</option>`).join("")}</select></div>
          <div class="form-field"><label>Owner</label><input class="input" id="nc-owner" value="Priya Nair" /></div>
          <div class="form-field"><label>Frequency</label><input class="input" id="nc-freq" value="Continuous" /></div>
          <div class="form-field"><label>Map to Obligation</label><select class="select" id="nc-obl"><option value="">— None —</option>${data.all_obligations.map(o=>`<option value="${esc(o.id)}">${esc(o.id)} — ${esc(o.title.slice(0,40))}</option>`).join("")}</select></div>
          <div class="form-field full"><label>Test Procedure</label><input class="input" id="nc-proc" placeholder="How effectiveness is verified..." /></div>
        </div>
      `,
      footerHtml: `<button class="btn btn-secondary" id="nc-cancel">Cancel</button><button class="btn btn-primary" id="nc-save">Create Control (Pending Approval)</button>`,
      onMount: () => {
        document.getElementById("nc-cancel").onclick = closeModal;
        document.getElementById("nc-save").onclick = async () => {
          const oid = document.getElementById("nc-obl").value;
          const res = await apiPost("/api/controls", {
            title: document.getElementById("nc-title").value,
            objective: document.getElementById("nc-obj").value,
            nature: document.getElementById("nc-nat").value,
            automation_level: document.getElementById("nc-auto").value,
            platform_area: document.getElementById("nc-area").value,
            owner: document.getElementById("nc-owner").value,
            frequency: document.getElementById("nc-freq").value,
            test_procedure: document.getElementById("nc-proc").value,
            obligation_ids: oid ? [oid] : [],
          });
          closeModal();
          toast(`Control ${res.id} created (status: pending_approval per FR-009).`, "success");
          renderControls(container);
        };
      },
    });
  });
}

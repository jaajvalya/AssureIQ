/** M01 Obligations Register, Applicability Filter, Reg Change & Contract Obligations. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDate, statusBadge } from "../core/formatters.js";
import { closeModal, openModal } from "../components/modal.js";
import { toast } from "../components/toast.js";

export async function renderObligations(container) {
  let filters = { legal_entity: "", domain: "", role: "", type: "" };
  let tab = "register";

  const loadAndDraw = async () => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => { if (v) params.set(k, v); });
    const data = await apiGet(`/api/obligations?${params.toString()}`);

    container.innerHTML = `
      <div class="page-header">
        <div class="page-title-wrap">
          <div class="page-eyebrow">Module M01 · FR-001..FR-005 · Regulatory, Standard, Contractual &amp; Internal</div>
          <h1 class="page-title">Obligations Register &amp; Regulatory Change</h1>
          <p class="page-subtitle">Single source of truth for all applicable laws, standards, DPAs/BAAs, and internal policies—with entity/domain/role applicability filtering and automated control review flagging on amendment.</p>
        </div>
        <div class="page-actions">
          <button class="btn btn-secondary" id="btn-bulk-import">Bulk CSV Import (FR-005)</button>
          <button class="btn btn-primary" id="btn-new-obl">+ New Obligation</button>
        </div>
      </div>

      <div class="tabs">
        <button class="tab-btn ${tab === "register" ? "active" : ""}" data-tab="register">Obligations Register (${data.obligations.length})</button>
        <button class="tab-btn ${tab === "contracts" ? "active" : ""}" data-tab="contracts">Contractual Obligations — DPA / BAA / DSA / SLA (${data.contracts.length})</button>
      </div>

      ${tab === "register" ? `
        <div class="card">
          <div class="filter-bar">
            <select class="select" id="flt-type">
              <option value="">All Obligation Types</option>
              <option value="regulatory" ${filters.type === "regulatory" ? "selected" : ""}>Regulatory</option>
              <option value="standard" ${filters.type === "standard" ? "selected" : ""}>Industry Standard</option>
              <option value="contractual" ${filters.type === "contractual" ? "selected" : ""}>Contractual</option>
              <option value="internal" ${filters.type === "internal" ? "selected" : ""}>Internal Policy</option>
            </select>
            <select class="select" id="flt-entity">
              <option value="">All Legal Entities</option>
              ${data.filter_options.legal_entities.map((e) => `<option value="${esc(e)}" ${filters.legal_entity === e ? "selected" : ""}>${esc(e)}</option>`).join("")}
            </select>
            <select class="select" id="flt-domain">
              <option value="">All Data Domains</option>
              ${data.filter_options.domains.map((d) => `<option value="${esc(d)}" ${filters.domain === d ? "selected" : ""}>${esc(d)}</option>`).join("")}
            </select>
            <select class="select" id="flt-role">
              <option value="">All Statutory Roles</option>
              ${data.filter_options.roles.map((r) => `<option value="${esc(r)}" ${filters.role === r ? "selected" : ""}>${esc(r)}</option>`).join("")}
            </select>
            <button class="btn btn-secondary btn-sm" id="btn-reset-filters">Reset</button>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Obligation &amp; Source</th>
                  <th>Type &amp; Jurisdiction</th>
                  <th>Applicability &amp; Owner</th>
                  <th>Mapped Controls</th>
                  <th>Version &amp; Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                ${data.obligations.map((o) => `
                  <tr>
                    <td style="max-width:340px;">
                      <span class="mono text-blue" style="font-weight:700;">${esc(o.id)}</span>
                      <span class="cell-title">${esc(o.title)}</span>
                      <span class="cell-sub">${esc(o.source_document)} · <strong>${esc(o.clause)}</strong></span>
                      ${o.amendment_notes ? `<span class="cell-sub text-amber">Amendment: ${esc(o.amendment_notes)}</span>` : ""}
                    </td>
                    <td>
                      <span class="badge badge-blue" style="text-transform:capitalize;">${esc(o.obligation_type)}</span>
                      <span class="cell-sub">${esc(o.jurisdiction)}</span>
                      <span class="cell-sub">Eff: ${fmtDate(o.effective_date)}</span>
                    </td>
                    <td style="max-width:240px;">
                      <div style="font-size:12.5px;">${esc(o.applicability_criteria)}</div>
                      <span class="cell-sub">Owner: <strong>${esc(o.owner)}</strong></span>
                    </td>
                    <td>
                      ${o.mapped_controls.length
                        ? o.mapped_controls.map((m) => `<span class="badge badge-slate mono" style="margin:0 4px 4px 0;">${esc(m.control_id)}</span>`).join("")
                        : `<span class="badge badge-rose">Unmapped Gap (FR-007)</span>`}
                    </td>
                    <td>
                      <div class="mono" style="font-weight:700;margin-bottom:4px;">v${esc(o.version)}</div>
                      ${statusBadge(o.status)}
                    </td>
                    <td>
                      <button class="btn btn-soft-blue btn-xs" data-amend-obl="${esc(o.id)}" data-cur-ver="${esc(o.version)}">Amend (Reg Change)</button>
                    </td>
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
              <h2 class="card-title">Contractual Obligations Register (FR-004)</h2>
              <p class="card-desc">DPAs (GDPR Art. 28), HIPAA BAAs (45 CFR 164.504(e)), Data Sharing Agreements &amp; SLAs with expiry monitoring</p>
            </div>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Contract ID &amp; Counterparty</th>
                  <th>Agreement Type</th>
                  <th>Obligation Clauses</th>
                  <th>Linked Datasets</th>
                  <th>Expiry Date</th>
                  <th>Owner</th>
                </tr>
              </thead>
              <tbody>
                ${data.contracts.map((c) => {
                  const daysLeft = Math.ceil((new Date(c.expiry_date) - Date.now()) / 86400000);
                  return `
                    <tr>
                      <td><span class="mono muted">${esc(c.id)}</span><span class="cell-title">${esc(c.counterparty)}</span></td>
                      <td><span class="badge badge-blue">${esc(c.agreement_type)}</span></td>
                      <td style="max-width:300px;">${esc(c.clauses)}</td>
                      <td class="mono">${esc(c.linked_datasets)}</td>
                      <td>
                        <div>${fmtDate(c.expiry_date)}</div>
                        <span class="badge ${daysLeft <= 45 ? "badge-amber" : "badge-emerald"}">${daysLeft}d remaining</span>
                      </td>
                      <td>${esc(c.owner)}</td>
                    </tr>
                  `;
                }).join("")}
              </tbody>
            </table>
          </div>
        </div>
      `}
    `;

    container.querySelectorAll("[data-tab]").forEach((b) => {
      b.addEventListener("click", () => { tab = b.dataset.tab; loadAndDraw(); });
    });

    ["type", "entity", "domain", "role"].forEach((k) => {
      document.getElementById(`flt-${k}`)?.addEventListener("change", (e) => {
        filters[k === "entity" ? "legal_entity" : k] = e.target.value;
        loadAndDraw();
      });
    });

    document.getElementById("btn-reset-filters")?.addEventListener("click", () => {
      filters = { legal_entity: "", domain: "", role: "", type: "" };
      loadAndDraw();
    });

    // Amend obligation modal (FR-003 / UAT-01)
    container.querySelectorAll("[data-amend-obl]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const oid = btn.dataset.amendObl;
        const curVer = btn.dataset.curVer;
        const nextVer = (parseFloat(curVer) + 0.1).toFixed(1);
        openModal({
          title: `Record Regulatory Amendment — ${oid}`,
          bodyHtml: `
            <p class="muted" style="margin-top:0;">Recording an amendment creates a new version history entry and automatically flags all mapped controls as <strong>review_required</strong> (FR-003 / UAT-01).</p>
            <div class="form-grid">
              <div class="form-field">
                <label>New Version</label>
                <input class="input" id="am-ver" value="${esc(nextVer)}" />
              </div>
              <div class="form-field">
                <label>Effective Date</label>
                <input class="input" type="date" id="am-date" value="${new Date().toISOString().slice(0, 10)}" />
              </div>
              <div class="form-field full">
                <label>Amendment Summary</label>
                <textarea class="textarea" id="am-summary" placeholder="Describe the regulatory amendment or statutory guidance update..."></textarea>
              </div>
            </div>
          `,
          footerHtml: `<button class="btn btn-secondary" id="am-cancel">Cancel</button><button class="btn btn-primary" id="am-submit">Publish Amendment &amp; Flag Controls</button>`,
          onMount: () => {
            document.getElementById("am-cancel").onclick = closeModal;
            document.getElementById("am-submit").onclick = async () => {
              const res = await apiPost(`/api/obligations/${oid}/amend`, {
                version: document.getElementById("am-ver").value,
                effective_date: document.getElementById("am-date").value,
                change_summary: document.getElementById("am-summary").value,
              });
              closeModal();
              toast(`Obligation ${oid} amended to v${res.version}. Flagged ${res.flagged_controls.length} linked control(s) for review.`, "success");
              loadAndDraw();
            };
          },
        });
      });
    });

    // Create new obligation modal (FR-001)
    document.getElementById("btn-new-obl")?.addEventListener("click", () => {
      openModal({
        title: "Register New Compliance Obligation (FR-001)",
        bodyHtml: `
          <div class="form-grid">
            <div class="form-field full"><label>Obligation Title</label><input class="input" id="no-title" placeholder="e.g., DORA ICT Data Resilience Testing" /></div>
            <div class="form-field"><label>Source Document</label><input class="input" id="no-src" placeholder="e.g., Regulation (EU) 2022/2554" /></div>
            <div class="form-field"><label>Clause / Article</label><input class="input" id="no-clause" placeholder="e.g., Art. 24-25" /></div>
            <div class="form-field">
              <label>Obligation Type</label>
              <select class="select" id="no-type">
                <option value="regulatory">Regulatory</option>
                <option value="standard">Industry Standard</option>
                <option value="contractual">Contractual</option>
                <option value="internal">Internal Policy</option>
              </select>
            </div>
            <div class="form-field"><label>Jurisdiction</label><input class="input" id="no-jur" value="EU / EEA" /></div>
            <div class="form-field"><label>Effective Date</label><input class="input" type="date" id="no-eff" value="${new Date().toISOString().slice(0, 10)}" /></div>
            <div class="form-field"><label>Owner</label><input class="input" id="no-owner" value="Marcus Chen" /></div>
            <div class="form-field full"><label>Applicability Criteria</label><input class="input" id="no-app" placeholder="Entities, domains, data categories, statutory role" /></div>
          </div>
        `,
        footerHtml: `<button class="btn btn-secondary" id="no-cancel">Cancel</button><button class="btn btn-primary" id="no-save">Save Obligation</button>`,
        onMount: () => {
          document.getElementById("no-cancel").onclick = closeModal;
          document.getElementById("no-save").onclick = async () => {
            const res = await apiPost("/api/obligations", {
              title: document.getElementById("no-title").value,
              source_document: document.getElementById("no-src").value,
              clause: document.getElementById("no-clause").value,
              obligation_type: document.getElementById("no-type").value,
              jurisdiction: document.getElementById("no-jur").value,
              effective_date: document.getElementById("no-eff").value,
              owner: document.getElementById("no-owner").value,
              applicability_criteria: document.getElementById("no-app").value,
            });
            closeModal();
            toast(`Obligation ${res.id} registered and logged in audit trail.`, "success");
            loadAndDraw();
          };
        },
      });
    });

    // Bulk CSV import modal (FR-005)
    document.getElementById("btn-bulk-import")?.addEventListener("click", () => {
      const sample = `title,source_document,clause,obligation_type,jurisdiction,owner\nDORA Operational Resilience Logging,Reg (EU) 2022/2554,Art. 17,regulatory,EU / EEA,Marcus Chen\nISO 27701 Privacy Control Review,ISO/IEC 27701,Clause 7.2,standard,Global,Dr. Henrik Lind`;
      openModal({
        title: "Bulk CSV Import Obligations (FR-005)",
        bodyHtml: `
          <p class="muted" style="margin-top:0;">Valid rows are created immediately; invalid rows are rejected with row-level reasons.</p>
          <textarea class="textarea mono" id="csv-input" style="min-height:140px;">${sample}</textarea>
        `,
        footerHtml: `<button class="btn btn-secondary" id="csv-cancel">Cancel</button><button class="btn btn-primary" id="csv-run">Validate &amp; Import CSV</button>`,
        onMount: () => {
          document.getElementById("csv-cancel").onclick = closeModal;
          document.getElementById("csv-run").onclick = async () => {
            const res = await apiPost("/api/obligations/bulk-import", { csv: document.getElementById("csv-input").value });
            closeModal();
            toast(`Bulk import completed: ${res.created.length} created, ${res.rejected.length} rejected.${res.rejected.length ? ` Row ${res.rejected[0].row}: ${res.rejected[0].reason}` : ""}`, res.rejected.length ? "warning" : "success");
            loadAndDraw();
          };
        },
      });
    });
  };

  loadAndDraw();
}

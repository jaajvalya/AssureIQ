/** Enterprise Compliance Framework Configuration (Pillars A, B, C — 12 Domains). */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDateTime } from "../core/formatters.js";
import { closeModal, openModal } from "../components/modal.js";
import { toast } from "../components/toast.js";

let activePillar = "ALL";
let searchTerm = "";

function modeBadge(mode) {
  const map = {
    enforced: ["badge-emerald", "Enforced"],
    advisory: ["badge-amber", "Advisory"],
    audit_only: ["badge-blue", "Audit Only"],
    disabled: ["badge-slate", "Disabled"],
  };
  const [cls, label] = map[mode] || ["badge-slate", mode];
  return `<span class="badge ${cls}">${esc(label)}</span>`;
}

function formatParamLabel(key) {
  return String(key)
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

function formatParamVal(val) {
  if (typeof val === "boolean") return val ? "Enabled" : "Off";
  return String(val);
}

export async function renderConfiguration(container, navigate) {
  const data = await apiGet("/api/compliance-config");
  const s = data.summary;
  const pillars = data.pillars || [];

  const q = searchTerm.trim().toLowerCase();
  const visiblePillars = pillars
    .filter((p) => activePillar === "ALL" || p.code === activePillar)
    .map((p) => ({
      ...p,
      domains: p.domains
        .map((d) => ({
          ...d,
          items: d.items.filter((it) => {
            if (!q) return true;
            return (
              it.name.toLowerCase().includes(q) ||
              it.item_code.toLowerCase().includes(q) ||
              it.description.toLowerCase().includes(q) ||
              it.domain_name.toLowerCase().includes(q) ||
              it.scope.toLowerCase().includes(q) ||
              it.owner.toLowerCase().includes(q)
            );
          }),
        }))
        .filter((d) => !q || d.items.length > 0),
    }))
    .filter((p) => !q || p.domains.length > 0);

  container.innerHTML = `
    <div class="page-header">
      <div class="page-title-wrap">
        <div class="page-eyebrow">Enterprise Compliance Framework · Pillars A, B, C · 12 Domains</div>
        <h1 class="page-title">Compliance Configuration</h1>
        <p class="page-subtitle">Configure External Compliance, Internal Compliance, and Compliance Assurance baselines, enforcement modes, review cadences, and operational thresholds.</p>
      </div>
      <div class="page-actions">
        <button class="btn btn-secondary btn-sm" id="cfg-btn-audit">Audit Trail (M15)</button>
        <button class="btn btn-primary btn-sm" id="cfg-btn-add">+ Add Framework Rule</button>
      </div>
    </div>

    <!-- Framework Readiness KPI Row -->
    <div class="grid-4" style="margin-bottom:10px;">
      <div class="kpi-card">
        <div class="kpi-top">
          <span class="kpi-label">Framework Readiness</span>
          <span class="badge badge-emerald tnum">${s.readiness_pct}%</span>
        </div>
        <div class="kpi-value">${s.enabled_items}<span class="home-kpi-denom"> / ${s.total_items}</span></div>
        <div class="kpi-foot">Active standards, policies &amp; assurance workflows</div>
      </div>

      <div class="kpi-card">
        <div class="kpi-top">
          <span class="kpi-label">Enforced Baselines</span>
          <span class="badge badge-blue">Active Gate</span>
        </div>
        <div class="kpi-value">${s.enforced_items}</div>
        <div class="kpi-foot">Actively blocking or gating non-compliant actions</div>
      </div>

      <div class="kpi-card">
        <div class="kpi-top">
          <span class="kpi-label">Advisory &amp; Audit-Only</span>
          <span class="badge badge-amber">Monitor</span>
        </div>
        <div class="kpi-value">${s.advisory_items + s.audit_only_items}</div>
        <div class="kpi-foot">${s.advisory_items} advisory · ${s.audit_only_items} audit-only · ${s.disabled_items} disabled</div>
      </div>

      <div class="kpi-card">
        <div class="kpi-top">
          <span class="kpi-label">Framework Coverage</span>
          <span class="badge badge-slate">A · B · C</span>
        </div>
        <div class="kpi-value">${s.domain_count}<span class="home-kpi-denom"> Domains</span></div>
        <div class="kpi-foot">External (3) · Internal (4) · Assurance (5)</div>
      </div>
    </div>

    <!-- Interactive 3-Pillar Overview Selector (A, B, C) -->
    <div class="grid-3" style="margin-bottom:10px;">
      ${pillars
        .map((p) => {
          const isSelected = activePillar === p.code;
          return `
            <button class="pillar-card ${isSelected ? "active" : ""}" data-select-pillar="${esc(p.code)}">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:5px;">
                <div style="display:flex;align-items:center;gap:7px;">
                  <span class="pillar-letter">${esc(p.code)}</span>
                  <span class="pillar-name">${esc(p.name)}</span>
                </div>
                <span class="badge badge-blue tnum">${p.enabled}/${p.total}</span>
              </div>
              <div class="pillar-sub">${esc(p.subtitle)}</div>
              <div class="progress-track" style="margin:7px 0;">
                <div class="progress-fill ${p.readiness_pct >= 90 ? "emerald" : ""}" style="width:${p.readiness_pct}%;"></div>
              </div>
              <div class="pillar-domain-chips">
                ${p.domains.map((d) => `<span class="pillar-domain-chip">${esc(d.name)}</span>`).join("")}
              </div>
            </button>
          `;
        })
        .join("")}
    </div>

    <!-- Filter Toolbar -->
    <div class="cfg-toolbar">
      <div class="tabs" style="margin-bottom:0;">
        <button class="tab-btn ${activePillar === "ALL" ? "active" : ""}" data-tab-pillar="ALL">All Pillars (A, B, C)</button>
        ${pillars
          .map(
            (p) =>
              `<button class="tab-btn ${activePillar === p.code ? "active" : ""}" data-tab-pillar="${esc(p.code)}">${esc(p.code)}. ${esc(p.name)} (${p.total})</button>`
          )
          .join("")}
      </div>
      <div style="display:flex;align-items:center;gap:8px;flex:1;justify-content:flex-end;min-width:220px;">
        <input class="input" id="cfg-search" style="width:260px;max-width:100%;" placeholder="Filter rules, standards, owners, scopes…" value="${esc(searchTerm)}" />
      </div>
    </div>

    <!-- Pillars & 12 Domain Sections -->
    <div class="stack-16">
      ${visiblePillars.length
        ? visiblePillars
            .map(
              (p) => `
          <section class="cfg-pillar-section">
            <div class="cfg-pillar-banner">
              <div style="display:flex;align-items:center;gap:9px;">
                <span class="pillar-letter lg">${esc(p.code)}</span>
                <div>
                  <h2 style="margin:0;font-size:15px;font-weight:700;color:#0F172A;">${esc(p.code)}. ${esc(p.name)}</h2>
                  <div style="font-size:12px;color:#64748B;">${esc(p.subtitle)}</div>
                </div>
              </div>
              <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
                <span class="badge badge-emerald tnum">${p.enforced} enforced</span>
                <button class="btn btn-secondary btn-xs" data-bulk-pillar="${esc(p.code)}" data-bulk-mode="enforced">Enforce All</button>
                <button class="btn btn-secondary btn-xs" data-bulk-pillar="${esc(p.code)}" data-bulk-mode="advisory">Advisory Mode</button>
              </div>
            </div>

            <div class="stack-16">
              ${p.domains
                .map(
                  (d) => `
                <div class="card">
                  <div class="card-header">
                    <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                      <h3 class="card-title">${esc(d.name)}</h3>
                      <span class="badge badge-blue tnum">${d.enabled}/${d.total} active</span>
                      <span class="badge badge-slate tnum">${d.live_metric.count} ${esc(d.live_metric.unit)}</span>
                    </div>
                    <button class="btn btn-soft-blue btn-xs" data-goto-route="${esc(d.linked_route)}">Open Module →</button>
                  </div>
                  <div class="card-body flush">
                    <div class="cfg-item-list">
                      ${d.items
                        .map((it) => {
                          const paramEntries = Object.entries(it.settings || {});
                          return `
                            <div class="cfg-item-row ${it.enabled ? "" : "cfg-disabled"}">
                              <div class="cfg-item-toggle">
                                <label class="switch" title="${it.enabled ? "Disable rule" : "Enable rule"}">
                                  <input type="checkbox" data-toggle-id="${esc(it.id)}" ${it.enabled ? "checked" : ""} />
                                  <span class="switch-slider"></span>
                                </label>
                              </div>
                              <div class="cfg-item-main">
                                <div class="cfg-item-top">
                                  <span class="mono text-blue" style="font-weight:700;font-size:11.5px;">${esc(it.item_code)}</span>
                                  <span class="cfg-item-title">${esc(it.name)}</span>
                                  ${modeBadge(it.enforcement_mode)}
                                </div>
                                <div class="cfg-item-desc">${esc(it.description)}</div>
                                <div class="cfg-item-meta">
                                  <span><strong>Scope:</strong> ${esc(it.scope)}</span>
                                  <span><strong>Owner:</strong> ${esc(it.owner)}</span>
                                  <span><strong>Cadence:</strong> ${esc(it.review_cadence)}</span>
                                  <span class="muted">Updated ${fmtDateTime(it.updated_at)} by ${esc(it.updated_by)}</span>
                                </div>
                                ${paramEntries.length
                                  ? `<div class="cfg-param-chips">
                                      ${paramEntries
                                        .map(
                                          ([k, v]) =>
                                            `<span class="cfg-param-chip"><span class="muted">${esc(formatParamLabel(k))}:</span> <strong>${esc(formatParamVal(v))}</strong></span>`
                                        )
                                        .join("")}
                                    </div>`
                                  : ""}
                              </div>
                              <div class="cfg-item-actions">
                                <button class="btn btn-secondary btn-xs" data-edit-id="${esc(it.id)}">Configure</button>
                              </div>
                            </div>
                          `;
                        })
                        .join("")}
                    </div>
                  </div>
                </div>
              `
                )
                .join("")}
            </div>
          </section>
        `
            )
            .join("")
        : `<div class="card"><div class="card-body muted" style="text-align:center;padding:24px;">No compliance configuration items match "<strong>${esc(searchTerm)}</strong>".</div></div>`}
    </div>
  `;

  // Pillar card click toggles filter
  container.querySelectorAll("[data-select-pillar]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const code = btn.dataset.selectPillar;
      activePillar = activePillar === code ? "ALL" : code;
      renderConfiguration(container, navigate);
    });
  });

  // Tab filter
  container.querySelectorAll("[data-tab-pillar]").forEach((btn) => {
    btn.addEventListener("click", () => {
      activePillar = btn.dataset.tabPillar;
      renderConfiguration(container, navigate);
    });
  });

  // Search filter (preserves focus)
  const searchInput = document.getElementById("cfg-search");
  searchInput?.addEventListener("input", (e) => {
    searchTerm = e.target.value;
    const pos = e.target.selectionStart || searchTerm.length;
    renderConfiguration(container, navigate).then(() => {
      const nextInput = document.getElementById("cfg-search");
      if (nextInput) {
        nextInput.focus();
        nextInput.setSelectionRange(pos, pos);
      }
    });
  });

  // Open linked module
  container.querySelectorAll("[data-goto-route]").forEach((btn) => {
    btn.addEventListener("click", () => navigate(btn.dataset.gotoRoute));
  });

  document.getElementById("cfg-btn-audit")?.addEventListener("click", () => navigate("governance"));

  // Quick toggle enable/disable
  container.querySelectorAll("[data-toggle-id]").forEach((cb) => {
    cb.addEventListener("change", async () => {
      const id = cb.dataset.toggleId;
      try {
        const res = await apiPost(`/api/compliance-config/${id}/toggle`, {});
        toast(
          `${res.item.item_code} ${res.item.enabled ? "enabled" : "disabled"} (${res.item.enforcement_mode}). Logged to M15 audit chain.`,
          "success"
        );
      } finally {
        renderConfiguration(container, navigate);
      }
    });
  });

  // Bulk Pillar Enforcement Mode
  container.querySelectorAll("[data-bulk-pillar]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const code = btn.dataset.bulkPillar;
      const mode = btn.dataset.bulkMode;
      const res = await apiPost(`/api/compliance-config/pillar/${code}/mode`, { enforcement_mode: mode });
      toast(`Pillar ${code}: set ${res.updated_count} configuration items to '${mode}'.`, "success");
      renderConfiguration(container, navigate);
    });
  });

  // Configure existing item modal
  const itemById = Object.fromEntries((data.items || []).map((it) => [it.id, it]));
  container.querySelectorAll("[data-edit-id]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const it = itemById[btn.dataset.editId];
      if (!it) return;
      const settingsObj = { ...(it.settings || {}) };
      const settingsKeys = Object.keys(settingsObj);

      openModal({
        title: `Configure ${it.item_code} — ${it.name}`,
        bodyHtml: `
          <div class="form-grid">
            <div class="form-field full">
              <label>Rule / Standard Name</label>
              <input class="input" id="ec-name" value="${esc(it.name)}" />
            </div>
            <div class="form-field full">
              <label>Description</label>
              <textarea class="textarea" id="ec-desc" style="min-height:56px;">${esc(it.description)}</textarea>
            </div>
            <div class="form-field">
              <label>Enforcement Mode</label>
              <select class="select" id="ec-mode">
                <option value="enforced" ${it.enforcement_mode === "enforced" ? "selected" : ""}>Enforced (Active Gate / Mandatory)</option>
                <option value="advisory" ${it.enforcement_mode === "advisory" ? "selected" : ""}>Advisory (Warn &amp; Track)</option>
                <option value="audit_only" ${it.enforcement_mode === "audit_only" ? "selected" : ""}>Audit Only (Log Telemetry)</option>
                <option value="disabled" ${it.enforcement_mode === "disabled" ? "selected" : ""}>Disabled</option>
              </select>
            </div>
            <div class="form-field">
              <label>Review Cadence</label>
              <select class="select" id="ec-cadence">
                ${["Continuous", "Daily", "Weekly", "Monthly", "Quarterly", "Semi-Annual", "Annual"]
                  .map((c) => `<option value="${c}" ${it.review_cadence === c ? "selected" : ""}>${c}</option>`)
                  .join("")}
              </select>
            </div>
            <div class="form-field">
              <label>Accountable Owner</label>
              <input class="input" id="ec-owner" value="${esc(it.owner)}" />
            </div>
            <div class="form-field">
              <label>Organizational Scope</label>
              <input class="input" id="ec-scope" value="${esc(it.scope)}" />
            </div>
          </div>

          <div style="margin-top:12px;padding-top:10px;border-top:1px solid #EDF2F7;">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
              <strong style="font-size:12.5px;color:#0F172A;">Framework Parameters &amp; Thresholds</strong>
              <span class="muted" style="font-size:11px;">Persisted to SQLite &amp; M15 Audit Chain</span>
            </div>
            <div class="form-grid" id="ec-params-grid">
              ${settingsKeys
                .map((k) => {
                  const val = settingsObj[k];
                  if (typeof val === "boolean") {
                    return `
                      <div class="form-field">
                        <label>${esc(formatParamLabel(k))}</label>
                        <select class="select" data-param-key="${esc(k)}" data-param-type="boolean">
                          <option value="true" ${val ? "selected" : ""}>Enabled (true)</option>
                          <option value="false" ${!val ? "selected" : ""}>Disabled (false)</option>
                        </select>
                      </div>
                    `;
                  }
                  if (typeof val === "number") {
                    return `
                      <div class="form-field">
                        <label>${esc(formatParamLabel(k))}</label>
                        <input type="number" step="any" class="input" data-param-key="${esc(k)}" data-param-type="number" value="${esc(val)}" />
                      </div>
                    `;
                  }
                  return `
                    <div class="form-field">
                      <label>${esc(formatParamLabel(k))}</label>
                      <input class="input" data-param-key="${esc(k)}" data-param-type="string" value="${esc(val)}" />
                    </div>
                  `;
                })
                .join("")}
            </div>
            <div style="display:flex;gap:6px;margin-top:8px;">
              <input class="input" id="ec-new-key" placeholder="Add parameter key (e.g. sla_days)" style="flex:1;" />
              <input class="input" id="ec-new-val" placeholder="Value (e.g. 14 or true)" style="flex:1;" />
            </div>
          </div>
        `,
        footerHtml: `<button class="btn btn-secondary" id="ec-cancel">Cancel</button><button class="btn btn-primary" id="ec-save">Save Configuration</button>`,
        onMount: () => {
          document.getElementById("ec-cancel").onclick = closeModal;
          document.getElementById("ec-save").onclick = async () => {
            const updatedSettings = {};
            document.querySelectorAll("[data-param-key]").forEach((el) => {
              const k = el.dataset.paramKey;
              const t = el.dataset.paramType;
              if (t === "boolean") updatedSettings[k] = el.value === "true";
              else if (t === "number") updatedSettings[k] = Number(el.value);
              else updatedSettings[k] = el.value;
            });
            const extraKey = document.getElementById("ec-new-key").value.trim().replace(/\s+/g, "_").toLowerCase();
            const extraValRaw = document.getElementById("ec-new-val").value.trim();
            if (extraKey && extraValRaw) {
              if (extraValRaw === "true" || extraValRaw === "false") updatedSettings[extraKey] = extraValRaw === "true";
              else if (!Number.isNaN(Number(extraValRaw))) updatedSettings[extraKey] = Number(extraValRaw);
              else updatedSettings[extraKey] = extraValRaw;
            }
            const mode = document.getElementById("ec-mode").value;
            await apiPost(`/api/compliance-config/${it.id}/update`, {
              name: document.getElementById("ec-name").value,
              description: document.getElementById("ec-desc").value,
              enforcement_mode: mode,
              enabled: mode !== "disabled",
              review_cadence: document.getElementById("ec-cadence").value,
              owner: document.getElementById("ec-owner").value,
              scope: document.getElementById("ec-scope").value,
              settings: updatedSettings,
            });
            closeModal();
            toast(`Saved configuration for ${it.item_code}.`, "success");
            renderConfiguration(container, navigate);
          };
        },
      });
    });
  });

  // Add new configuration rule modal
  document.getElementById("cfg-btn-add")?.addEventListener("click", () => {
    const domainsByPillar = Object.fromEntries(pillars.map((p) => [p.code, p.domains]));
    const defaultPillar = activePillar !== "ALL" ? activePillar : "A";
    const renderDomainOptions = (code) =>
      (domainsByPillar[code] || [])
        .map((d) => `<option value="${esc(d.key)}">${esc(d.name)}</option>`)
        .join("");

    openModal({
      title: "Add Enterprise Compliance Framework Rule",
      bodyHtml: `
        <div class="form-grid">
          <div class="form-field">
            <label>Framework Pillar</label>
            <select class="select" id="ncfg-pillar">
              ${pillars
                .map((p) => `<option value="${esc(p.code)}" ${p.code === defaultPillar ? "selected" : ""}>${esc(p.code)}. ${esc(p.name)}</option>`)
                .join("")}
            </select>
          </div>
          <div class="form-field">
            <label>Compliance Domain</label>
            <select class="select" id="ncfg-domain">${renderDomainOptions(defaultPillar)}</select>
          </div>
          <div class="form-field">
            <label>Rule Code</label>
            <input class="input" id="ncfg-code" placeholder="e.g., REG-DORA or SEC-ZERO" />
          </div>
          <div class="form-field">
            <label>Enforcement Mode</label>
            <select class="select" id="ncfg-mode">
              <option value="enforced">Enforced</option>
              <option value="advisory">Advisory</option>
              <option value="audit_only">Audit Only</option>
            </select>
          </div>
          <div class="form-field full">
            <label>Requirement / Standard Name</label>
            <input class="input" id="ncfg-name" placeholder="e.g., EU DORA Digital Operational Resilience Baseline" />
          </div>
          <div class="form-field full">
            <label>Description</label>
            <textarea class="textarea" id="ncfg-desc" style="min-height:56px;" placeholder="Define enforcement expectations, operational controls, and assurance requirements..."></textarea>
          </div>
          <div class="form-field">
            <label>Accountable Owner</label>
            <input class="input" id="ncfg-owner" value="Marcus Chen" />
          </div>
          <div class="form-field">
            <label>Organizational Scope</label>
            <input class="input" id="ncfg-scope" value="Enterprise Data Platform" />
          </div>
          <div class="form-field">
            <label>Review Cadence</label>
            <select class="select" id="ncfg-cadence">
              <option value="Quarterly">Quarterly</option>
              <option value="Monthly">Monthly</option>
              <option value="Semi-Annual">Semi-Annual</option>
              <option value="Annual">Annual</option>
              <option value="Continuous">Continuous</option>
            </select>
          </div>
          <div class="form-field">
            <label>Initial Parameter (key=value, optional)</label>
            <input class="input" id="ncfg-param" placeholder="e.g., rto_hours=4" />
          </div>
        </div>
      `,
      footerHtml: `<button class="btn btn-secondary" id="ncfg-cancel">Cancel</button><button class="btn btn-primary" id="ncfg-save">Create Configuration Rule</button>`,
      onMount: () => {
        const pSel = document.getElementById("ncfg-pillar");
        const dSel = document.getElementById("ncfg-domain");
        pSel.onchange = () => {
          dSel.innerHTML = renderDomainOptions(pSel.value);
        };
        document.getElementById("ncfg-cancel").onclick = closeModal;
        document.getElementById("ncfg-save").onclick = async () => {
          const settings = {};
          const rawParam = document.getElementById("ncfg-param").value.trim();
          if (rawParam.includes("=")) {
            const [k, v] = rawParam.split("=", 2).map((x) => x.trim());
            if (k && v) {
              settings[k] = v === "true" || v === "false" ? v === "true" : !Number.isNaN(Number(v)) ? Number(v) : v;
            }
          }
          const res = await apiPost("/api/compliance-config", {
            pillar_code: pSel.value,
            domain_key: dSel.value,
            item_code: document.getElementById("ncfg-code").value,
            name: document.getElementById("ncfg-name").value,
            description: document.getElementById("ncfg-desc").value,
            enforcement_mode: document.getElementById("ncfg-mode").value,
            owner: document.getElementById("ncfg-owner").value,
            scope: document.getElementById("ncfg-scope").value,
            review_cadence: document.getElementById("ncfg-cadence").value,
            settings,
          });
          closeModal();
          toast(`Added ${res.item.item_code} under ${res.item.domain_name}.`, "success");
          renderConfiguration(container, navigate);
        };
      },
    });
  });
}

/** Admin IAM Setup — 1. Persona, 2. User Group, 3. Users, 4. Role. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDateTime, statusBadge } from "../core/formatters.js";
import { closeModal, openModal } from "../components/modal.js";
import { toast } from "../components/toast.js";

let activeTab = "personas";
let userSearch = "";
let userStatusFilter = "";

const LINES = [
  "Executive Management",
  "First Line",
  "Second Line",
  "Second Line (Privacy)",
  "Third Line (Independent)",
  "Platform Admin",
];

const LANDING_ROUTES = [
  ["home", "Home Dashboard"],
  ["executive", "Executive Posture"],
  ["edp-areas", "EDP Areas (A01–A10)"],
  ["configuration", "Compliance Config"],
  ["obligations", "Obligations Register"],
  ["controls", "Controls & Mapping"],
  ["risks", "Risk Register"],
  ["incidents", "Incidents & Breaches"],
  ["audit-flow", "Audit Process Flow"],
  ["audit-findings", "Audit Findings"],
  ["assurance", "Assurance & Maturity"],
  ["admin", "Admin (IAM)"],
];

const PERM_LABELS = {
  "dashboard:read": "Executive Dashboards (Read)",
  "obligations:write": "Obligations & Amendments (Write)",
  "controls:write": "Control Library (Write)",
  "controls:approve": "2nd-Line Control Approval",
  "policies:enforce": "Policy-as-Code & Gates",
  "evidence:write": "WORM Evidence Collection",
  "exceptions:approve": "Waiver / Exception Approval",
  "issues:retest_close": "Issue Retest & Closure",
  "incidents:manage": "Incidents & 72h Breach Clock",
  "audit:write_findings": "3rd-Line Auditor Findings",
  "audit:export_pack": "RPT-15 Audit Pack Export",
  "config:manage": "Compliance Framework Config",
  "admin:manage_iam": "Admin IAM Management",
};

function renderGuardrailPills(r) {
  const pills = [];
  if (r.readonly_management) pills.push(`<span class="badge badge-slate">3rd-Line Read-Only</span>`);
  if (r.can_approve_second_line) pills.push(`<span class="badge badge-blue">2nd-Line Approver</span>`);
  if (r.can_approve_high_risk_exception) pills.push(`<span class="badge badge-amber">High-Risk Waiver</span>`);
  if (r.can_write_auditor_findings) pills.push(`<span class="badge badge-emerald">Audit Workpapers</span>`);
  if (r.can_manage_admin) pills.push(`<span class="badge badge-rose">IAM Admin</span>`);
  return pills.length ? pills.join(" ") : `<span class="muted" style="font-size:11.5px;">Standard Operator</span>`;
}

export async function renderAdmin(container, navigate) {
  const data = await apiGet("/api/admin");
  const s = data.summary;
  const personas = data.personas || [];
  const groups = data.groups || [];
  const users = data.users || [];
  const roles = data.roles || [];
  const allPerms = data.all_permissions || Object.keys(PERM_LABELS);

  const primaryActionLabel = {
    personas: "+ New Persona",
    groups: "+ New User Group",
    users: "+ Add User",
    roles: "+ Define Role",
  }[activeTab];

  const renderPersonasTab = () => `
    <div class="card">
      <div class="card-header">
        <div>
          <h2 class="card-title">1. Personas (${personas.length})</h2>
          <p class="card-desc">Three Lines operating personas binding default RBAC roles, workspace landing views, and color identities.</p>
        </div>
        <button class="btn btn-primary btn-xs" id="btn-tab-add-persona">+ New Persona</button>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Persona</th>
              <th>Line of Defense</th>
              <th>Default Role</th>
              <th>Landing Route</th>
              <th>Assigned Users</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            ${personas
              .map(
                (p) => `
              <tr>
                <td style="max-width:300px;">
                  <div style="display:flex;align-items:center;gap:7px;">
                    <span class="dot" style="background:${esc(p.accent_color)};width:9px;height:9px;"></span>
                    <span class="cell-title" style="display:inline;">${esc(p.name)}</span>
                    <span class="mono muted" style="font-size:11px;">${esc(p.key)}</span>
                  </div>
                  <span class="cell-sub">${esc(p.title)}</span>
                  <span class="cell-sub">${esc(p.description)}</span>
                </td>
                <td><span class="badge badge-slate">${esc(p.line_of_defense)}</span></td>
                <td><span class="badge badge-blue">${esc(p.default_role_name)}</span></td>
                <td><span class="mono" style="font-size:11.5px;">#${esc(p.landing_route)}</span></td>
                <td class="tnum"><strong>${p.user_count}</strong> user(s)</td>
                <td>${statusBadge(p.status)}</td>
                <td><button class="btn btn-secondary btn-xs" data-edit-persona="${esc(p.id)}">Edit</button></td>
              </tr>
            `
              )
              .join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;

  const renderGroupsTab = () => `
    <div class="card">
      <div class="card-header">
        <div>
          <h2 class="card-title">2. User Groups (${groups.length})</h2>
          <p class="card-desc">Organize users into Three Lines teams, domain steward groups, and governance committees with EDP area scoping.</p>
        </div>
        <button class="btn btn-primary btn-xs" id="btn-tab-add-group">+ New User Group</button>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>User Group</th>
              <th>Type &amp; Scope</th>
              <th>Default Role</th>
              <th>Owner</th>
              <th>Members</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            ${groups
              .map(
                (g) => `
              <tr>
                <td style="max-width:280px;">
                  <span class="mono text-blue" style="font-weight:700;font-size:11.5px;">${esc(g.code)}</span>
                  <span class="cell-title">${esc(g.name)}</span>
                  <span class="cell-sub">${esc(g.description)}</span>
                </td>
                <td>
                  <span class="badge badge-slate">${esc(g.group_type)}</span>
                  <span class="cell-sub">${esc(g.edp_scope)}</span>
                </td>
                <td><span class="badge badge-blue">${esc(g.default_role_name)}</span></td>
                <td>${esc(g.owner)}</td>
                <td style="max-width:240px;">
                  <div style="display:flex;flex-wrap:wrap;gap:4px;">
                    ${g.members.length
                      ? g.members.map((m) => `<span class="cfg-param-chip">${esc(m.full_name)}</span>`).join("")
                      : `<span class="muted" style="font-size:11.5px;">No members</span>`}
                  </div>
                </td>
                <td>${statusBadge(g.status)}</td>
                <td><button class="btn btn-secondary btn-xs" data-edit-group="${esc(g.id)}">Manage</button></td>
              </tr>
            `
              )
              .join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;

  const q = userSearch.trim().toLowerCase();
  const filteredUsers = users.filter((u) => {
    if (userStatusFilter && u.status !== userStatusFilter) return false;
    if (!q) return true;
    return (
      u.full_name.toLowerCase().includes(q) ||
      u.email.toLowerCase().includes(q) ||
      u.department.toLowerCase().includes(q) ||
      u.role_name.toLowerCase().includes(q) ||
      u.persona_name.toLowerCase().includes(q)
    );
  });

  const renderUsersTab = () => `
    <div class="card">
      <div class="card-header">
        <div>
          <h2 class="card-title">3. Enterprise Users (${filteredUsers.length} of ${users.length})</h2>
          <p class="card-desc">Provision user identities, assign personas, RBAC roles, multi-group memberships, and SSO/MFA enforcement.</p>
        </div>
        <button class="btn btn-primary btn-xs" id="btn-tab-add-user">+ Add User</button>
      </div>
      <div class="filter-bar">
        <input class="input" id="adm-user-search" style="width:260px;" placeholder="Search name, email, department, role…" value="${esc(userSearch)}" />
        <select class="select" id="adm-user-status">
          <option value="">All Statuses</option>
          <option value="active" ${userStatusFilter === "active" ? "selected" : ""}>Active</option>
          <option value="suspended" ${userStatusFilter === "suspended" ? "selected" : ""}>Suspended</option>
          <option value="offboarded" ${userStatusFilter === "offboarded" ? "selected" : ""}>Offboarded</option>
        </select>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>User</th>
              <th>Persona</th>
              <th>Assigned Role</th>
              <th>User Groups</th>
              <th>SSO &amp; MFA</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            ${filteredUsers
              .map(
                (u) => `
              <tr>
                <td>
                  <span class="cell-title">${esc(u.full_name)}</span>
                  <span class="cell-sub mono">${esc(u.username)} · ${esc(u.email)}</span>
                  <span class="cell-sub">${esc(u.job_title)} · ${esc(u.department)}</span>
                </td>
                <td>
                  <span style="display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:600;color:#0F172A;">
                    <span class="dot" style="background:${esc(u.persona_color)};"></span>
                    ${esc(u.persona_name)}
                  </span>
                </td>
                <td>
                  <span class="badge badge-blue">${esc(u.role_name)}</span>
                  <span class="cell-sub mono">${esc(u.role_code)}</span>
                </td>
                <td style="max-width:220px;">
                  <div style="display:flex;flex-wrap:wrap;gap:4px;">
                    ${u.group_names.length
                      ? u.group_names.map((gn) => `<span class="cfg-param-chip">${esc(gn)}</span>`).join("")
                      : `<span class="muted" style="font-size:11.5px;">Unassigned</span>`}
                  </div>
                </td>
                <td>
                  <div style="font-size:12px;font-weight:500;">${esc(u.sso_provider)}</div>
                  <span class="badge ${u.mfa_enabled ? "badge-emerald" : "badge-rose"}" style="margin-top:3px;">${u.mfa_enabled ? "MFA On" : "MFA Off"}</span>
                </td>
                <td>
                  ${statusBadge(u.status)}
                  <span class="cell-sub">${u.last_login_at ? fmtDateTime(u.last_login_at) : "Never logged in"}</span>
                  ${u.has_password ? "" : `<span class="badge badge-slate" style="margin-top:3px;">No password set</span>`}
                </td>
                <td><button class="btn btn-secondary btn-xs" data-edit-user="${esc(u.id)}">Edit</button></td>
              </tr>
            `
              )
              .join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;

  const renderRolesTab = () => `
    <div class="card">
      <div class="card-header">
        <div>
          <h2 class="card-title">4. RBAC Roles &amp; Three Lines Guardrails (${roles.length})</h2>
          <p class="card-desc">Define role-based permissions, Segregation of Duties (SoD) authorities, and 3rd-line read-only independence.</p>
        </div>
        <button class="btn btn-primary btn-xs" id="btn-tab-add-role">+ Define Role</button>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Role</th>
              <th>Line of Defense</th>
              <th>Three Lines &amp; SoD Guardrails</th>
              <th>Module Permissions</th>
              <th>Users</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            ${roles
              .map(
                (r) => `
              <tr>
                <td style="max-width:250px;">
                  <span class="mono text-blue" style="font-weight:700;font-size:11.5px;">${esc(r.code)}</span>
                  <span class="cell-title">${esc(r.name)}</span>
                  <span class="cell-sub">${esc(r.description)}</span>
                </td>
                <td><span class="badge badge-slate">${esc(r.line_of_defense)}</span></td>
                <td style="max-width:230px;"><div style="display:flex;flex-wrap:wrap;gap:4px;">${renderGuardrailPills(r)}</div></td>
                <td style="max-width:270px;">
                  <div style="display:flex;flex-wrap:wrap;gap:4px;">
                    ${(r.permissions || [])
                      .map((p) => `<span class="cfg-param-chip mono" style="font-size:10.5px;">${esc(p)}</span>`)
                      .join("")}
                  </div>
                </td>
                <td class="tnum"><strong>${r.user_count}</strong></td>
                <td>${statusBadge(r.status)}</td>
                <td><button class="btn btn-secondary btn-xs" data-edit-role="${esc(r.id)}">Edit</button></td>
              </tr>
            `
              )
              .join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;

  container.innerHTML = `
    <div class="page-header">
      <div class="page-title-wrap">
        <div class="page-eyebrow">Platform Administration · Identity, Access &amp; Three Lines IAM</div>
        <h1 class="page-title">Admin — Personas, User Groups, Users &amp; Roles</h1>
        <p class="page-subtitle">Configure enterprise Personas, User Groups, Users, and RBAC Roles with Segregation of Duties (SoD) and M15 immutable audit logging.</p>
      </div>
      <div class="page-actions">
        <button class="btn btn-secondary btn-sm" id="adm-btn-audit">IAM Audit Log</button>
        <button class="btn btn-primary btn-sm" id="adm-btn-primary">${esc(primaryActionLabel)}</button>
      </div>
    </div>

    <!-- Interactive 4-Pillar IAM Summary Strip -->
    <div class="grid-4" style="margin-bottom:10px;">
      <button class="kpi-card kpi-interactive" data-switch-tab="personas">
        <div class="kpi-top">
          <span class="kpi-label">1. Personas</span>
          <span class="badge badge-blue">Three Lines</span>
        </div>
        <div class="kpi-value">${s.personas_active}<span class="home-kpi-denom"> / ${s.personas_total}</span></div>
        <div class="kpi-foot">Active operating personas configured</div>
      </button>

      <button class="kpi-card kpi-interactive" data-switch-tab="groups">
        <div class="kpi-top">
          <span class="kpi-label">2. User Groups</span>
          <span class="badge badge-slate tnum">${s.memberships_total} links</span>
        </div>
        <div class="kpi-value">${s.groups_active}<span class="home-kpi-denom"> / ${s.groups_total}</span></div>
        <div class="kpi-foot">Teams, domains &amp; governance committees</div>
      </button>

      <button class="kpi-card kpi-interactive" data-switch-tab="users">
        <div class="kpi-top">
          <span class="kpi-label">3. Users</span>
          <span class="badge badge-emerald tnum">${s.mfa_pct}% MFA</span>
        </div>
        <div class="kpi-value">${s.users_active}<span class="home-kpi-denom"> / ${s.users_total}</span></div>
        <div class="kpi-foot">Active SSO-provisioned identities</div>
      </button>

      <button class="kpi-card kpi-interactive" data-switch-tab="roles">
        <div class="kpi-top">
          <span class="kpi-label">4. RBAC Roles</span>
          <span class="badge badge-amber tnum">${s.sod_guarded_roles} SoD</span>
        </div>
        <div class="kpi-value">${s.roles_active}<span class="home-kpi-denom"> / ${s.roles_total}</span></div>
        <div class="kpi-foot">Granular permissions &amp; 3rd-line separation</div>
      </button>
    </div>

    <!-- Section Tabs -->
    <div class="tabs">
      <button class="tab-btn ${activeTab === "personas" ? "active" : ""}" data-switch-tab="personas">1. Persona (${personas.length})</button>
      <button class="tab-btn ${activeTab === "groups" ? "active" : ""}" data-switch-tab="groups">2. User Group (${groups.length})</button>
      <button class="tab-btn ${activeTab === "users" ? "active" : ""}" data-switch-tab="users">3. Users (${users.length})</button>
      <button class="tab-btn ${activeTab === "roles" ? "active" : ""}" data-switch-tab="roles">4. Role (${roles.length})</button>
    </div>

    ${activeTab === "personas" ? renderPersonasTab() : ""}
    ${activeTab === "groups" ? renderGroupsTab() : ""}
    ${activeTab === "users" ? renderUsersTab() : ""}
    ${activeTab === "roles" ? renderRolesTab() : ""}
  `;

  // Tab switching
  container.querySelectorAll("[data-switch-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      activeTab = btn.dataset.switchTab;
      renderAdmin(container, navigate);
    });
  });

  document.getElementById("adm-btn-audit")?.addEventListener("click", () => navigate("governance"));

  // Users search & filter
  const searchEl = document.getElementById("adm-user-search");
  searchEl?.addEventListener("input", (e) => {
    userSearch = e.target.value;
    const pos = e.target.selectionStart || userSearch.length;
    renderAdmin(container, navigate).then(() => {
      const next = document.getElementById("adm-user-search");
      if (next) {
        next.focus();
        next.setSelectionRange(pos, pos);
      }
    });
  });
  document.getElementById("adm-user-status")?.addEventListener("change", (e) => {
    userStatusFilter = e.target.value;
    renderAdmin(container, navigate);
  });

  // --- Modal helpers ---
  const openPersonaModal = (existing = null) => {
    const isEdit = Boolean(existing);
    openModal({
      title: isEdit ? `Edit Persona — ${existing.name}` : "Create New Persona",
      bodyHtml: `
        <div class="form-grid">
          <div class="form-field">
            <label>Persona Name</label>
            <input class="input" id="ap-name" value="${esc(existing?.name || "")}" placeholder="e.g., AI Risk Lead" />
          </div>
          <div class="form-field">
            <label>Persona Key</label>
            <input class="input" id="ap-key" value="${esc(existing?.key || "")}" placeholder="e.g., ai_risk_lead" ${isEdit ? "disabled" : ""} />
          </div>
          <div class="form-field full">
            <label>Role Title</label>
            <input class="input" id="ap-title" value="${esc(existing?.title || "")}" placeholder="e.g., Head of AI Governance (2nd Line)" />
          </div>
          <div class="form-field">
            <label>Line of Defense</label>
            <select class="select" id="ap-line">
              ${LINES.map((l) => `<option value="${esc(l)}" ${existing?.line_of_defense === l ? "selected" : ""}>${esc(l)}</option>`).join("")}
            </select>
          </div>
          <div class="form-field">
            <label>Default RBAC Role</label>
            <select class="select" id="ap-role">
              ${roles.map((r) => `<option value="${esc(r.id)}" ${existing?.default_role_id === r.id ? "selected" : ""}>${esc(r.name)} (${esc(r.code)})</option>`).join("")}
            </select>
          </div>
          <div class="form-field">
            <label>Default Landing Page</label>
            <select class="select" id="ap-route">
              ${LANDING_ROUTES.map(([id, lbl]) => `<option value="${id}" ${(existing?.landing_route || "home") === id ? "selected" : ""}>${esc(lbl)}</option>`).join("")}
            </select>
          </div>
          <div class="form-field">
            <label>Badge Accent Color</label>
            <input class="input" id="ap-color" value="${esc(existing?.accent_color || "#2563EB")}" />
          </div>
          ${isEdit ? `
            <div class="form-field">
              <label>Status</label>
              <select class="select" id="ap-status">
                <option value="active" ${existing.status === "active" ? "selected" : ""}>Active</option>
                <option value="inactive" ${existing.status === "inactive" ? "selected" : ""}>Inactive</option>
              </select>
            </div>
          ` : ""}
          <div class="form-field full">
            <label>Responsibilities &amp; Scope</label>
            <textarea class="textarea" id="ap-desc" style="min-height:56px;">${esc(existing?.description || "")}</textarea>
          </div>
        </div>
      `,
      footerHtml: `<button class="btn btn-secondary" id="ap-cancel">Cancel</button><button class="btn btn-primary" id="ap-save">${isEdit ? "Save Persona" : "Create Persona"}</button>`,
      onMount: () => {
        document.getElementById("ap-cancel").onclick = closeModal;
        document.getElementById("ap-save").onclick = async () => {
          const payload = {
            name: document.getElementById("ap-name").value,
            key: document.getElementById("ap-key").value,
            title: document.getElementById("ap-title").value,
            line_of_defense: document.getElementById("ap-line").value,
            default_role_id: document.getElementById("ap-role").value,
            landing_route: document.getElementById("ap-route").value,
            accent_color: document.getElementById("ap-color").value,
            description: document.getElementById("ap-desc").value,
          };
          if (isEdit) {
            payload.status = document.getElementById("ap-status").value;
            await apiPost(`/api/admin/personas/${existing.id}/update`, payload);
            toast(`Updated persona '${payload.name}'.`, "success");
          } else {
            await apiPost("/api/admin/personas", payload);
            toast(`Created persona '${payload.name}'.`, "success");
          }
          closeModal();
          renderAdmin(container, navigate);
        };
      },
    });
  };

  const openGroupModal = (existing = null) => {
    const isEdit = Boolean(existing);
    const currentMembers = new Set(existing?.member_ids || []);
    openModal({
      title: isEdit ? `Manage User Group — ${existing.name}` : "Create New User Group",
      bodyHtml: `
        <div class="form-grid">
          <div class="form-field">
            <label>Group Code</label>
            <input class="input" id="ag-code" value="${esc(existing?.code || "")}" placeholder="e.g., GRP-DATA-STEWARDS" ${isEdit ? "disabled" : ""} />
          </div>
          <div class="form-field">
            <label>Group Type</label>
            <select class="select" id="ag-type">
              ${["Three Lines", "Functional", "Governance Committee", "Domain"]
                .map((t) => `<option value="${t}" ${existing?.group_type === t ? "selected" : ""}>${t}</option>`)
                .join("")}
            </select>
          </div>
          <div class="form-field full">
            <label>Group Name</label>
            <input class="input" id="ag-name" value="${esc(existing?.name || "")}" placeholder="e.g., Regional Privacy Stewards" />
          </div>
          <div class="form-field">
            <label>Default Role</label>
            <select class="select" id="ag-role">
              ${roles.map((r) => `<option value="${esc(r.id)}" ${existing?.default_role_id === r.id ? "selected" : ""}>${esc(r.name)}</option>`).join("")}
            </select>
          </div>
          <div class="form-field">
            <label>Group Owner</label>
            <input class="input" id="ag-owner" value="${esc(existing?.owner || "Marcus Chen")}" />
          </div>
          <div class="form-field">
            <label>EDP Area Scope</label>
            <input class="input" id="ag-scope" value="${esc(existing?.edp_scope || "All Areas (A01–A10)")}" />
          </div>
          ${isEdit ? `
            <div class="form-field">
              <label>Status</label>
              <select class="select" id="ag-status">
                <option value="active" ${existing.status === "active" ? "selected" : ""}>Active</option>
                <option value="inactive" ${existing.status === "inactive" ? "selected" : ""}>Inactive</option>
              </select>
            </div>
          ` : ""}
          <div class="form-field full">
            <label>Description</label>
            <textarea class="textarea" id="ag-desc" style="min-height:48px;">${esc(existing?.description || "")}</textarea>
          </div>
        </div>
        <div style="margin-top:10px;padding-top:10px;border-top:1px solid #EDF2F7;">
          <label style="display:block;font-size:12px;font-weight:600;color:#0F172A;margin-bottom:6px;">Group Members (${users.length} directory users)</label>
          <div class="adm-check-grid">
            ${users
              .map(
                (u) => `
              <label class="adm-check-item">
                <input type="checkbox" class="ag-member-cb" value="${esc(u.id)}" ${currentMembers.has(u.id) ? "checked" : ""} />
                <span><strong>${esc(u.full_name)}</strong> <span class="muted">(${esc(u.role_code)})</span></span>
              </label>
            `
              )
              .join("")}
          </div>
        </div>
      `,
      footerHtml: `<button class="btn btn-secondary" id="ag-cancel">Cancel</button><button class="btn btn-primary" id="ag-save">${isEdit ? "Save Group" : "Create Group"}</button>`,
      onMount: () => {
        document.getElementById("ag-cancel").onclick = closeModal;
        document.getElementById("ag-save").onclick = async () => {
          const member_ids = Array.from(document.querySelectorAll(".ag-member-cb:checked")).map((c) => c.value);
          const payload = {
            code: document.getElementById("ag-code").value,
            name: document.getElementById("ag-name").value,
            group_type: document.getElementById("ag-type").value,
            default_role_id: document.getElementById("ag-role").value,
            owner: document.getElementById("ag-owner").value,
            edp_scope: document.getElementById("ag-scope").value,
            description: document.getElementById("ag-desc").value,
            member_ids,
          };
          if (isEdit) {
            payload.status = document.getElementById("ag-status").value;
            await apiPost(`/api/admin/groups/${existing.id}/update`, payload);
            toast(`Updated user group '${payload.name}' (${member_ids.length} members).`, "success");
          } else {
            await apiPost("/api/admin/groups", payload);
            toast(`Created user group '${payload.name}'.`, "success");
          }
          closeModal();
          renderAdmin(container, navigate);
        };
      },
    });
  };

  const openUserModal = (existing = null) => {
    const isEdit = Boolean(existing);
    const currentGroups = new Set(existing?.group_ids || []);
    openModal({
      title: isEdit ? `Edit User — ${existing.full_name}` : "Provision Enterprise User",
      bodyHtml: `
        <div class="form-grid">
          <div class="form-field">
            <label>Full Name</label>
            <input class="input" id="au-name" value="${esc(existing?.full_name || "")}" placeholder="e.g., Meera Krishnan" />
          </div>
          <div class="form-field">
            <label>Work Email</label>
            <input class="input" id="au-email" value="${esc(existing?.email || "")}" placeholder="meera.krishnan@pramaan.io" ${isEdit ? "disabled" : ""} />
          </div>
          <div class="form-field">
            <label>Job Title</label>
            <input class="input" id="au-title" value="${esc(existing?.job_title || "")}" placeholder="e.g., Privacy Counsel" />
          </div>
          <div class="form-field">
            <label>Department</label>
            <input class="input" id="au-dept" value="${esc(existing?.department || "")}" placeholder="e.g., Legal & Privacy" />
          </div>
          <div class="form-field">
            <label>Assigned Persona</label>
            <select class="select" id="au-persona">
              ${personas.map((p) => `<option value="${esc(p.id)}" ${existing?.persona_id === p.id ? "selected" : ""}>${esc(p.name)} (${esc(p.line_of_defense)})</option>`).join("")}
            </select>
          </div>
          <div class="form-field">
            <label>Assigned RBAC Role</label>
            <select class="select" id="au-role">
              ${roles.map((r) => `<option value="${esc(r.id)}" ${existing?.role_id === r.id ? "selected" : ""}>${esc(r.name)} (${esc(r.code)})</option>`).join("")}
            </select>
          </div>
          <div class="form-field">
            <label>SSO Identity Provider</label>
            <select class="select" id="au-sso">
              ${["Okta SAML", "Entra ID OIDC", "PingFederate SAML", "Local"]
                .map((s) => `<option value="${s}" ${(existing?.sso_provider || "Okta SAML") === s ? "selected" : ""}>${s}</option>`)
                .join("")}
            </select>
          </div>
          <div class="form-field">
            <label>MFA Enforcement</label>
            <select class="select" id="au-mfa">
              <option value="true" ${existing?.mfa_enabled !== false ? "selected" : ""}>MFA Enforced</option>
              <option value="false" ${existing?.mfa_enabled === false ? "selected" : ""}>MFA Exempt (Not Recommended)</option>
            </select>
          </div>
          <div class="form-field full">
            <label for="au-password">${existing?.has_password ? "Reset Password (leave blank to keep the current one)" : "Temporary Password (needed before this user can sign in)"}</label>
            <input class="input" id="au-password" type="password" autocomplete="new-password" maxlength="128" placeholder="At least 10 characters; the user must replace it at first sign-in" />
          </div>
          ${isEdit ? `
            <div class="form-field full">
              <label>Account Status</label>
              <select class="select" id="au-status">
                <option value="active" ${existing.status === "active" ? "selected" : ""}>Active</option>
                <option value="suspended" ${existing.status === "suspended" ? "selected" : ""}>Suspended</option>
                <option value="offboarded" ${existing.status === "offboarded" ? "selected" : ""}>Offboarded (Leaver Revoked)</option>
              </select>
            </div>
          ` : ""}
        </div>
        <div style="margin-top:10px;padding-top:10px;border-top:1px solid #EDF2F7;">
          <label style="display:block;font-size:12px;font-weight:600;color:#0F172A;margin-bottom:6px;">User Group Memberships</label>
          <div class="adm-check-grid">
            ${groups
              .map(
                (g) => `
              <label class="adm-check-item">
                <input type="checkbox" class="au-group-cb" value="${esc(g.id)}" ${currentGroups.has(g.id) ? "checked" : ""} />
                <span><strong>${esc(g.name)}</strong> <span class="muted">(${esc(g.code)})</span></span>
              </label>
            `
              )
              .join("")}
          </div>
        </div>
      `,
      footerHtml: `<button class="btn btn-secondary" id="au-cancel">Cancel</button><button class="btn btn-primary" id="au-save">${isEdit ? "Save User" : "Provision User"}</button>`,
      onMount: () => {
        document.getElementById("au-cancel").onclick = closeModal;
        document.getElementById("au-save").onclick = async () => {
          const group_ids = Array.from(document.querySelectorAll(".au-group-cb:checked")).map((c) => c.value);
          const payload = {
            full_name: document.getElementById("au-name").value,
            email: document.getElementById("au-email").value,
            job_title: document.getElementById("au-title").value,
            department: document.getElementById("au-dept").value,
            persona_id: document.getElementById("au-persona").value,
            role_id: document.getElementById("au-role").value,
            sso_provider: document.getElementById("au-sso").value,
            mfa_enabled: document.getElementById("au-mfa").value === "true",
            group_ids,
          };
          const password = document.getElementById("au-password").value;
          if (password) payload.password = password;
          if (isEdit) {
            payload.status = document.getElementById("au-status").value;
            await apiPost(`/api/admin/users/${existing.id}/update`, payload);
            toast(`Updated user '${payload.full_name}'.`, "success");
          } else {
            await apiPost("/api/admin/users", payload);
            toast(`Provisioned user '${payload.full_name}'.`, "success");
          }
          closeModal();
          renderAdmin(container, navigate);
        };
      },
    });
  };

  const openRoleModal = (existing = null) => {
    const isEdit = Boolean(existing);
    const currentPerms = new Set(existing?.permissions || ["dashboard:read"]);
    openModal({
      title: isEdit ? `Edit RBAC Role — ${existing.name}` : "Define New RBAC Role",
      bodyHtml: `
        <div class="form-grid">
          <div class="form-field">
            <label>Role Code</label>
            <input class="input" id="ar-code" value="${esc(existing?.code || "")}" placeholder="e.g., ROLE-STEWARD" ${isEdit ? "disabled" : ""} />
          </div>
          <div class="form-field">
            <label>Line of Defense</label>
            <select class="select" id="ar-line">
              ${LINES.map((l) => `<option value="${esc(l)}" ${existing?.line_of_defense === l ? "selected" : ""}>${esc(l)}</option>`).join("")}
            </select>
          </div>
          <div class="form-field full">
            <label>Role Name</label>
            <input class="input" id="ar-name" value="${esc(existing?.name || "")}" placeholder="e.g., Regional Compliance Reviewer" />
          </div>
          <div class="form-field full">
            <label>Description</label>
            <textarea class="textarea" id="ar-desc" style="min-height:48px;">${esc(existing?.description || "")}</textarea>
          </div>
          ${isEdit ? `
            <div class="form-field">
              <label>Status</label>
              <select class="select" id="ar-status">
                <option value="active" ${existing.status === "active" ? "selected" : ""}>Active</option>
                <option value="inactive" ${existing.status === "inactive" ? "selected" : ""}>Inactive</option>
              </select>
            </div>
          ` : ""}
        </div>

        <div style="margin-top:10px;padding-top:10px;border-top:1px solid #EDF2F7;">
          <label style="display:block;font-size:12px;font-weight:600;color:#0F172A;margin-bottom:6px;">Three Lines &amp; Segregation of Duties (SoD) Guardrails</label>
          <div class="adm-check-grid">
            <label class="adm-check-item"><input type="checkbox" id="ar-ro" ${existing?.readonly_management ? "checked" : ""} /><span>3rd-Line Read-Only on Management Tables</span></label>
            <label class="adm-check-item"><input type="checkbox" id="ar-2l" ${existing?.can_approve_second_line ? "checked" : ""} /><span>2nd-Line Control &amp; Retest Approver</span></label>
            <label class="adm-check-item"><input type="checkbox" id="ar-hr" ${existing?.can_approve_high_risk_exception ? "checked" : ""} /><span>High-Risk Exception / Waiver Sign-Off</span></label>
            <label class="adm-check-item"><input type="checkbox" id="ar-af" ${existing?.can_write_auditor_findings ? "checked" : ""} /><span>Write Independent Audit Findings (M13)</span></label>
            <label class="adm-check-item"><input type="checkbox" id="ar-ad" ${existing?.can_manage_admin ? "checked" : ""} /><span>Platform Admin &amp; IAM Management</span></label>
          </div>
        </div>

        <div style="margin-top:10px;padding-top:10px;border-top:1px solid #EDF2F7;">
          <label style="display:block;font-size:12px;font-weight:600;color:#0F172A;margin-bottom:6px;">Granular Module Permissions</label>
          <div class="adm-check-grid">
            ${allPerms
              .map(
                (p) => `
              <label class="adm-check-item">
                <input type="checkbox" class="ar-perm-cb" value="${esc(p)}" ${currentPerms.has(p) ? "checked" : ""} />
                <span><strong>${esc(PERM_LABELS[p] || p)}</strong> <span class="mono muted" style="font-size:10px;">${esc(p)}</span></span>
              </label>
            `
              )
              .join("")}
          </div>
        </div>
      `,
      footerHtml: `<button class="btn btn-secondary" id="ar-cancel">Cancel</button><button class="btn btn-primary" id="ar-save">${isEdit ? "Save Role" : "Create Role"}</button>`,
      onMount: () => {
        document.getElementById("ar-cancel").onclick = closeModal;
        document.getElementById("ar-save").onclick = async () => {
          const permissions = Array.from(document.querySelectorAll(".ar-perm-cb:checked")).map((c) => c.value);
          const payload = {
            code: document.getElementById("ar-code").value,
            name: document.getElementById("ar-name").value,
            line_of_defense: document.getElementById("ar-line").value,
            description: document.getElementById("ar-desc").value,
            readonly_management: document.getElementById("ar-ro").checked,
            can_approve_second_line: document.getElementById("ar-2l").checked,
            can_approve_high_risk_exception: document.getElementById("ar-hr").checked,
            can_write_auditor_findings: document.getElementById("ar-af").checked,
            can_manage_admin: document.getElementById("ar-ad").checked,
            permissions,
          };
          if (isEdit) {
            payload.status = document.getElementById("ar-status").value;
            await apiPost(`/api/admin/roles/${existing.id}/update`, payload);
            toast(`Updated role '${payload.name}'.`, "success");
          } else {
            await apiPost("/api/admin/roles", payload);
            toast(`Created role '${payload.name}'.`, "success");
          }
          closeModal();
          renderAdmin(container, navigate);
        };
      },
    });
  };

  // Wire primary action & per-tab buttons
  document.getElementById("adm-btn-primary")?.addEventListener("click", () => {
    if (activeTab === "personas") openPersonaModal();
    else if (activeTab === "groups") openGroupModal();
    else if (activeTab === "users") openUserModal();
    else openRoleModal();
  });

  document.getElementById("btn-tab-add-persona")?.addEventListener("click", () => openPersonaModal());
  document.getElementById("btn-tab-add-group")?.addEventListener("click", () => openGroupModal());
  document.getElementById("btn-tab-add-user")?.addEventListener("click", () => openUserModal());
  document.getElementById("btn-tab-add-role")?.addEventListener("click", () => openRoleModal());

  const personaMap = Object.fromEntries(personas.map((x) => [x.id, x]));
  const groupMap = Object.fromEntries(groups.map((x) => [x.id, x]));
  const userMap = Object.fromEntries(users.map((x) => [x.id, x]));
  const roleMap = Object.fromEntries(roles.map((x) => [x.id, x]));

  container.querySelectorAll("[data-edit-persona]").forEach((btn) => {
    btn.addEventListener("click", () => openPersonaModal(personaMap[btn.dataset.editPersona]));
  });
  container.querySelectorAll("[data-edit-group]").forEach((btn) => {
    btn.addEventListener("click", () => openGroupModal(groupMap[btn.dataset.editGroup]));
  });
  container.querySelectorAll("[data-edit-user]").forEach((btn) => {
    btn.addEventListener("click", () => openUserModal(userMap[btn.dataset.editUser]));
  });
  container.querySelectorAll("[data-edit-role]").forEach((btn) => {
    btn.addEventListener("click", () => openRoleModal(roleMap[btn.dataset.editRole]));
  });
}

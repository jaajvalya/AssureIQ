/** Shared application state, persona metadata, formatting & toast utilities. */

export const state = {
  route: "executive",
  role: "compliance",
  dashboardCache: null,
  selectedEdpArea: "A01",
};

export const ROLE_META = {
  compliance: { label: "Marcus Chen · 2nd Line Compliance", color: "#2563EB", readonly: false },
  executive: { label: "Elena Vance · Executive / CDO", color: "#1D4ED8", readonly: false },
  owner: { label: "Priya Nair · 1st Line Data Owner", color: "#059669", readonly: false },
  dpo: { label: "Dr. Henrik Lind · DPO (Privacy)", color: "#0284C7", readonly: false },
  auditor: { label: "Sarah Al-Mansoor · Internal Auditor (3rd Line)", color: "#64748B", readonly: true },
};

export function esc(val) {
  return String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function fmtDate(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
}

export function fmtDateTime(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("en-GB", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });
}

export function statusBadge(status) {
  const s = String(status || "").toLowerCase();
  const map = {
    active: ["badge-emerald", "Active"],
    effective: ["badge-emerald", "Effective"],
    compliant: ["badge-emerald", "Compliant"],
    on_target: ["badge-emerald", "On Target"],
    valid: ["badge-emerald", "Verified"],
    approved: ["badge-emerald", "Approved"],
    closed: ["badge-emerald", "Closed"],
    connected: ["badge-emerald", "Connected"],
    satisfactory: ["badge-emerald", "Satisfactory"],
    allow: ["badge-emerald", "ALLOW"],
    green: ["badge-emerald", "Green"],
    notified: ["badge-blue", "Notified"],
    allow_with_waiver: ["badge-blue", "ALLOW (Waiver)"],
    in_progress: ["badge-blue", "In Progress"],
    contained: ["badge-blue", "Contained"],
    amended: ["badge-blue", "Amended"],
    partially_effective: ["badge-amber", "Partially Effective"],
    review_required: ["badge-amber", "Review Required"],
    pending_approval: ["badge-amber", "Pending Approval"],
    pending_retest: ["badge-amber", "Pending Retest"],
    pending: ["badge-amber", "Pending"],
    attention: ["badge-amber", "Attention"],
    warning: ["badge-amber", "Warning"],
    warn: ["badge-amber", "WARN"],
    stale: ["badge-amber", "Stale"],
    yellow: ["badge-amber", "Yellow"],
    needs_improvement: ["badge-amber", "Needs Improvement"],
    quarantine: ["badge-amber", "QUARANTINE"],
    break_glass: ["badge-amber", "BREAK-GLASS"],
    deficient: ["badge-rose", "Deficient"],
    non_compliant: ["badge-rose", "Non-Compliant"],
    breach: ["badge-rose", "Threshold Breach"],
    block: ["badge-rose", "BLOCK"],
    critical: ["badge-rose", "Critical"],
    high: ["badge-rose", "High"],
    red: ["badge-rose", "Red"],
    open: ["badge-rose", "Open"],
    rejected: ["badge-rose", "Rejected"],
    revoked: ["badge-rose", "Revoked"],
    investigating: ["badge-rose", "Investigating"],
    unsatisfactory: ["badge-rose", "Unsatisfactory"],
    expired: ["badge-slate", "Expired"],
    retired: ["badge-slate", "Retired"],
    not_tested: ["badge-slate", "Not Tested"],
    medium: ["badge-amber", "Medium"],
    low: ["badge-blue", "Low"],
  };
  const [cls, label] = map[s] || ["badge-slate", status];
  return `<span class="badge ${cls}">${esc(label)}</span>`;
}

export function toast(message, type = "info") {
  const stack = document.getElementById("toast-stack");
  if (!stack) return;
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.innerHTML = esc(message);
  stack.appendChild(el);
  setTimeout(() => {
    el.style.opacity = "0";
    el.style.transition = "opacity 0.25s ease";
    setTimeout(() => el.remove(), 260);
  }, 4600);
}

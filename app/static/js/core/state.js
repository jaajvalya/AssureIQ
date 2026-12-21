/** Centralized application state & Three Lines persona metadata. */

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

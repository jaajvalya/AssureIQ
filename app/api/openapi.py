"""OpenAPI 3.1 Specification Generator (NFR-15 - API-first contract)."""

from __future__ import annotations

from typing import Any


def build_openapi_spec() -> dict[str, Any]:
    return {
        "openapi": "3.1.0",
        "info": {
            "title": "Attestra - Enterprise Data Platform Compliance Management API",
            "version": "2.0.0",
            "description": (
                "API-first Enterprise Data Platform (EDP) Compliance Management Platform covering "
                "Modules M01-M15, EDP Areas A01-A10 (45 elements), Policy-as-Code Enforcement Gates, "
                "NIST SP 800-55 Measures, SHA-256 WORM Evidence, Three Lines RBAC & Hash-Chained Audit Log."
            ),
        },
        "servers": [{"url": "http://127.0.0.1:8787", "description": "Local Enterprise Runtime"}],
        "components": {
            "securitySchemes": {"session": {"type": "apiKey", "in": "cookie", "name": "pramaan_session"}},
        },
        "security": [{"session": []}],
        "paths": {
            "/api/auth/login": {"post": {"summary": "Sign In with a Username or Email and Password", "security": []}},
            "/api/auth/logout": {"post": {"summary": "Sign Out and End the Session", "security": []}},
            "/api/auth/me": {"get": {"summary": "Signed-In User, Persona & Capabilities"}},
            "/api/auth/favourites": {"post": {"summary": "Add or Remove One of Your Favourite Pages (Up to 5)"}},
            "/api/auth/change-password": {"post": {"summary": "Change Your Own Password"}},
            "/api/dashboard": {"get": {"summary": "Figures for the Home Page, Menu Badges & Board Report"}},
            "/api/overview": {"get": {"summary": "Governance, Compliance & Audit Records for the Home Page"}},
            "/api/compliance-config": {
                "get": {"summary": "Enterprise Compliance Framework Configuration (Pillars A, B, C - 12 Domains)"},
                "post": {"summary": "Create Custom Compliance Framework Configuration Rule"},
            },
            "/api/compliance-config/{id}/toggle": {"post": {"summary": "Toggle Configuration Rule Enabled/Disabled State"}},
            "/api/compliance-config/{id}/update": {"post": {"summary": "Update Configuration Rule Mode, Scope, Owner & Parameters"}},
            "/api/compliance-config/pillar/{pillar_code}/mode": {"post": {"summary": "Bulk Update Enforcement Mode Across a Compliance Pillar (A/B/C)"}},
            "/api/admin": {"get": {"summary": "Admin IAM Directory - Personas, User Groups, Users & RBAC Roles"}},
            "/api/admin/personas": {"post": {"summary": "Create Compliance Persona"}},
            "/api/admin/personas/{id}/update": {"post": {"summary": "Update Compliance Persona"}},
            "/api/admin/groups": {"post": {"summary": "Create User Group & Initial Membership"}},
            "/api/admin/groups/{id}/update": {"post": {"summary": "Update User Group & Sync Members"}},
            "/api/admin/users": {"post": {"summary": "Provision Enterprise User Account"}},
            "/api/admin/users/{id}/update": {"post": {"summary": "Update User Role, Persona, Groups, MFA & Status"}},
            "/api/admin/roles": {"post": {"summary": "Define Custom RBAC Role & Three-Lines Guardrails"}},
            "/api/admin/roles/{id}/update": {"post": {"summary": "Update RBAC Role Permissions & Guardrails"}},
            "/api/search": {"get": {"summary": "Global Cross-Entity Search (obligations, controls, policies, assets, issues, evidence, incidents)"}},
            "/api/personas": {"get": {"summary": "Three Lines RBAC Persona Directory (M15)"}},
            "/api/obligations": {
                "get": {"summary": "List Obligations, Applicability Matrix & Contracts (M01)"},
                "post": {"summary": "Create Obligation (M01)"},
            },
            "/api/obligations/{id}/amend": {"post": {"summary": "Amend Obligation Version & Flag Mapped Controls for Review (FR-006)"}},
            "/api/obligations/bulk-import": {"post": {"summary": "Bulk Import Obligations via CSV or JSON (FR-002)"}},
            "/api/controls": {
                "get": {"summary": "List Control Framework, Obligation Mappings, Gaps & Orphans (M02)"},
                "post": {"summary": "Create Control & Initial Obligation Mappings (M02)"},
            },
            "/api/controls/map": {"post": {"summary": "Map Control to Obligation (Many-to-Many, FR-012)"}},
            "/api/controls/{id}/approve": {"post": {"summary": "Dual-Line Control Approval Workflow (Owner + 2nd Line, FR-016)"}},
            "/api/controls/{id}/run-test": {"post": {"summary": "Execute CCM or Periodic Control Test & Auto-Raise Deficiency Issue (M05)"}},
            "/api/policies": {"get": {"summary": "List Policy-as-Code Rules & Gate Decisions (M03, M04)"}},
            "/api/policies/evaluate": {"post": {"summary": "Evaluate Enforcement Gate (Normal / Dry-Run / Waiver / Auto-Issue)"}},
            "/api/gates/break-glass": {"post": {"summary": "Invoke Break-Glass Emergency Override (FR-046)"}},
            "/api/monitoring": {"get": {"summary": "CCM Control Tests & NIST SP 800-55 Measures (M05, M06)"}},
            "/api/measures/{id}/recompute": {"post": {"summary": "Deterministic Measure Recomputation from Source Telemetry (FR-076)"}},
            "/api/evidence": {
                "get": {"summary": "List WORM Evidence Repository & Verify All SHA-256 Digests (M07)"},
                "post": {"summary": "Collect & Seal Evidence Artifact with SHA-256 Hash (FR-085)"}},
            "/api/evidence/{id}/verify": {"post": {"summary": "Verify SHA-256 Tamper Integrity of Evidence Record (FR-086)"}},
            "/api/exceptions": {
                "get": {"summary": "List Policy Exceptions & Auto-Expire Overdue Waivers (M08)"},
                "post": {"summary": "Request Time-Bound Exception with Compensating Controls (FR-097)"}},
            "/api/exceptions/{id}/decision": {"post": {"summary": "Approve/Reject Exception with Strict SoD & Delegated Authority Matrix (FR-098)"}},
            "/api/issues": {
                "get": {"summary": "List Issues, CAPAs & Escalation Status (M09)"},
                "post": {"summary": "Create Remediation Issue / CAPA (M09)"}},
            "/api/issues/{id}/close": {"post": {"summary": "Close Issue Requiring Passed Retest Evidence & SoD (FR-110)"}},
            "/api/issues/{id}/escalate": {"post": {"summary": "Escalate Overdue Issue to Senior Governance (FR-111)"}},
            "/api/risks": {
                "get": {"summary": "List the Risk Register with Scores, Appetite & KRIs (M10)"},
                "post": {"summary": "Add a Risk (M10)"}},
            "/api/risks/{id}/history": {"get": {"summary": "List a Risk's Changes & Reviews (M10)"}},
            "/api/risks/{id}/update": {"post": {"summary": "Change a Risk; Raising Appetite or Accepting Above It Needs Authority (M10)"}},
            "/api/risks/{id}/review": {"post": {"summary": "Record a Periodic Risk Review (M10)"}},
            "/api/risks/{id}/close": {"post": {"summary": "Close a Risk with a Reason; Not by Its Owner (M10)"}},
            "/api/risks/{id}/reopen": {"post": {"summary": "Reopen a Closed Risk (M10)"}},
            "/api/incidents": {
                "get": {"summary": "List Incidents & 72h Breach Clocks (M11)"},
                "post": {"summary": "Log Data Incident / Start Statutory 72h GDPR Breach Clock (FR-135)"}},
            "/api/incidents/{id}/notify": {"post": {"summary": "Record Supervisory Authority / Individual Notification Timestamp (FR-136)"}},
            "/api/edp-areas": {"get": {"summary": "List All 10 EDP Areas (45 Elements), Assets, RoPA & Lineage Graph (A01-A10)"}},
            "/api/assets/discovery-scan": {"post": {"summary": "Trigger Automated Asset Discovery Scan & Flag Unregistered Tables (A01)"}},
            "/api/assets/{id}/impact": {"get": {"summary": "Run Downstream Lineage Blast-Radius Impact Analysis (A06)"}},
            "/api/assets/{id}/retention-action": {"post": {"summary": "Execute GDPR Retention Purge or Apply Legal Hold (A07, FR-089)"}},
            "/api/assurance": {"get": {"summary": "Internal Audit Workspace, Findings & CSF 2.0 Maturity Tracker (M13, M14)"}},
            "/api/audit": {"get": {"summary": "Audits with Their Stage, Findings & Issued Reports"}},
            "/api/audit/engagements": {"post": {"summary": "Plan an Audit (Internal Audit)"}},
            "/api/audit/engagements/{id}/update": {"post": {"summary": "Change an Audit's Scope, Lead or Dates (Internal Audit)"}},
            "/api/audit/engagements/{id}/advance": {"post": {"summary": "Move an Audit to Its Next Stage When Its Conditions Are Met (Internal Audit)"}},
            "/api/audit/heatmap": {"get": {"summary": "Audit Heatmap: EDP Areas by Controls, Findings, Issues, Evidence, Risks & Measures"}},
            "/api/audit/reports/{kind}": {
                "get": {"summary": "Draft Audit Report from Current Records (executive or technology)"},
                "post": {"summary": "Issue an Audit Report as a Frozen Copy (Internal Audit)"}},
            "/api/audit/issued/{id}": {"get": {"summary": "Read an Issued Audit Report & Check Its Hash"}},
            "/api/assurance/findings": {"post": {"summary": "Record Independent 3rd-Line Auditor Finding (FR-161)"}},
            "/api/assurance/findings/{id}/respond": {"post": {"summary": "Agree an Action, Owner & Due Date for a Finding (Management)"}},
            "/api/assurance/findings/{id}/complete": {"post": {"summary": "Mark a Finding's Action as Done (Management)"}},
            "/api/assurance/findings/{id}/check": {"post": {"summary": "Close a Finding or Send Its Action Back (Internal Audit)"}},
            "/api/assurance/audit-pack": {"get": {"summary": "Generate & Download Tamper-Evident Audit Pack (ZIP or JSON, FR-156)"}},
            "/api/maturity/{area_code}": {"post": {"summary": "Update NIST CSF 2.0 Maturity Tier Assessment (M14)"}},
            "/api/reports/board": {"post": {"summary": "Generate Executive Board Compliance Summary Report (RPT-01, M12)"}},
            "/api/governance": {"get": {"summary": "Audit Trail & Hash-Chain Verification (M15)"}},
            "/api/edp-governance": {"get": {"summary": "EDP Data Governance Controls, Councils, Domain Stewardship & Board Decisions"}},
            "/api/edp-governance/controls": {"post": {"summary": "Create an EDP Governance Control (ISO/IEC 38505-1 / DAMA-DMBOK)"}},
            "/api/edp-governance/councils": {"post": {"summary": "Create an EDP Governance Council Charter"}},
            "/api/edp-governance/councils/{council_id}/update": {"post": {"summary": "Update an EDP Governance Council Charter"}},
            "/api/edp-governance/domains/{domain_id}/update": {"post": {"summary": "Update EDP Domain Stewardship, Ownership & Attestation"}},
            "/api/edp-governance/decisions": {"post": {"summary": "Record an EDP Governance Council Decision"}},
            "/api/connectors": {"get": {"summary": "List Connectors, Recent Runs & Controls (Administrators)"}},
            "/api/connectors/{connector_id}/update": {"post": {"summary": "Save a Connector's Address, Scope, Schedule & Evidence Control"}},
            "/api/connectors/{connector_id}/test": {"post": {"summary": "Test a Connector's Address and Token"}},
            "/api/connectors/{connector_id}/sync": {"post": {"summary": "Start a Sync in the Background"}},
            "/api/uploads": {"post": {"summary": "Upload a Document, Asset List or Issue List (Raw File Body, up to 10 MB)"}},
            "/api/uploads/{file_id}/file": {"get": {"summary": "Download an Uploaded File"}},
            "/api/connectors/{connector_id}/records": {"get": {"summary": "List Records Read by a Connector"}},
            "/api/logs": {"get": {"summary": "List Application Logs (Administrators)"}},
            "/api/openapi.json": {"get": {"summary": "OpenAPI 3.1 Specification Document (NFR-15)"}},
        },
    }

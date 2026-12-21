"""OpenAPI 3.1 Specification Generator (NFR-14 Interoperability)."""

from __future__ import annotations

from typing import Any


def build_openapi_spec() -> dict[str, Any]:
    return {
        "openapi": "3.1.0",
        "info": {
            "title": "AssureIQ — Enterprise Data Platform Compliance API",
            "version": "1.0.0",
            "description": (
                "Open API for the Enterprise Data Platform Compliance Measuring & Enforcing Platform. "
                "Covers modules M01–M15 and EDP Areas A01–A10 with Three Lines RBAC, Segregation of Duties, "
                "Policy-as-Code enforcement, NIST SP 800-55 measures, and tamper-evident SHA-256 evidence."
            ),
        },
        "servers": [{"url": "http://127.0.0.1:8787"}],
        "components": {
            "securitySchemes": {
                "PersonaHeader": {
                    "type": "apiKey",
                    "in": "header",
                    "name": "X-AssureIQ-Role",
                    "description": "Active enterprise persona role (executive, compliance, owner, dpo, auditor)",
                }
            }
        },
        "paths": {
            "/api/dashboard": {"get": {"summary": "Executive compliance posture, KPIs, and area summary (M12, RPT-01..15)"}},
            "/api/search": {"get": {"summary": "Global cross-entity search across obligations, controls, policies, assets, issues"}},
            "/api/obligations": {
                "get": {"summary": "List obligations with applicability filtering (FR-001, FR-002)"},
                "post": {"summary": "Create a new compliance obligation (FR-001)"},
            },
            "/api/obligations/{id}/amend": {"post": {"summary": "Amend obligation version and flag mapped controls for review (FR-003, UAT-01)"}},
            "/api/obligations/bulk-import": {"post": {"summary": "Bulk CSV import of obligations with row validation (FR-005)"}},
            "/api/controls": {
                "get": {"summary": "List controls with obligation coverage and framework references (FR-006..008)"},
                "post": {"summary": "Create a new control (FR-006)"},
            },
            "/api/controls/{id}/approve": {"post": {"summary": "Approve control version change by owner or 2nd line (FR-009)"}},
            "/api/controls/{id}/run-test": {"post": {"summary": "Run CCM automated or periodic control test; auto-raises issue on deficiency (FR-018..020)"}},
            "/api/policies": {"get": {"summary": "List machine-readable policies and recent gate decisions (M03, M04)"}},
            "/api/policies/evaluate": {"post": {"summary": "Evaluate or dry-run simulate a policy with active waiver resolution (FR-010..016)"}},
            "/api/gates/break-glass": {"post": {"summary": "Invoke controlled break-glass bypass with mandatory justification and review task (FR-017)"}},
            "/api/measures": {"get": {"summary": "List NIST SP 800-55v1 measures with historical time series (FR-021..025)"}},
            "/api/measures/{id}/recompute": {"post": {"summary": "Deterministically recompute measure from data snapshot (NFR-10, UAT-13)"}},
            "/api/evidence": {"get": {"summary": "List tamper-evident SHA-256 evidence records (M07)"}},
            "/api/evidence/{id}/verify": {"post": {"summary": "Run cryptographic SHA-256 integrity verification on evidence item (FR-027)"}},
            "/api/exceptions": {
                "get": {"summary": "List exceptions & waivers with expiry status (M08)"},
                "post": {"summary": "Request a time-bound compliance exception (FR-030)"},
            },
            "/api/exceptions/{id}/decision": {"post": {"summary": "Approve, reject, or revoke an exception with SoD enforcement (FR-031, FR-048, UAT-12)"}},
            "/api/issues": {
                "get": {"summary": "List issues & remediation plans (M09)"},
                "post": {"summary": "Log a new deficiency or issue (FR-033)"},
            },
            "/api/issues/{id}/close": {"post": {"summary": "Close issue after mandatory retest verification and SoD check (FR-034, UAT-09)"}},
            "/api/risks": {"get": {"summary": "List data compliance risks and KRIs (M10)"}},
            "/api/incidents": {
                "get": {"summary": "List data incidents and active 72-hour GDPR breach clocks (M11)"},
                "post": {"summary": "Record a new data incident or personal-data breach (FR-038, FR-039)"},
            },
            "/api/incidents/{id}/notify": {"post": {"summary": "Record supervisory authority or affected individual notification timestamp (FR-039)"}},
            "/api/edp-areas": {"get": {"summary": "List all 10 EDP Areas (A01–A10), 45 elements, assets, RoPA, and lineage graph"}},
            "/api/assets/discovery-scan": {"post": {"summary": "Run unregistered asset discovery scan across EDP catalogs (FR-049, UAT-14)"}},
            "/api/assets/{id}/impact": {"get": {"summary": "Traverse downstream lineage graph for change impact & blast radius (FR-040, FR-124, UAT-05)"}},
            "/api/assets/{id}/retention-action": {"post": {"summary": "Execute retention deletion or legal hold on asset past retention (FR-139, UAT-06)"}},
            "/api/assurance/findings": {
                "get": {"summary": "List independent 3rd-line auditor findings (FR-045)"},
                "post": {"summary": "Record separate auditor-owned finding (3rd Line only, FR-045, NFR-18)"},
            },
            "/api/assurance/audit-pack": {"get": {"summary": "Export complete Audit Pack (JSON or ZIP) per scope and period (FR-043, RPT-15)"}},
            "/api/maturity": {"get": {"summary": "List CSF 2.0 maturity tiers across A01–A10 (FR-046, RPT-14)"}},
            "/api/maturity/{area_code}": {"post": {"summary": "Update maturity tiers and auto-generate gap closure backlog items (FR-046, UAT-15)"}},
            "/api/reports/board": {"post": {"summary": "Generate and archive Board Compliance & Risk Summary (FR-042, RPT-01, UAT-10)"}},
            "/api/audit-log": {"get": {"summary": "Query immutable hash-chained audit log and chain verification status (FR-047, NFR-06)"}},
            "/api/uat/run": {"post": {"summary": "Execute automated verification across all 15 UAT Scenarios (UAT-01..UAT-15)"}},
        },
    }

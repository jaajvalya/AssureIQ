"""EDP Governance Controls, Councils, Domain Stewardship & Board Decisions Seed Module."""

from __future__ import annotations

import json
import sqlite3

from app.core.crypto import utc_offset_date, utc_offset_iso

GOVERNANCE_PILLARS: list[str] = [
    "Evaluate",
    "Direct",
    "Monitor",
    "Stewardship",
    "Architecture",
    "Data Sharing",
    "Lifecycle",
    "AI Governance",
]

EDP_GOVERNANCE_CONTROLS: list[tuple[str, ...]] = [
    (
        "CTL-GOV-01",
        "Enterprise Data Governance Council Charter & Quarterly Attestation",
        "Maintain an executive-sponsored Data Governance Council charter with quarterly policy ratification, risk appetite review, and Three Lines accountability sign-off.",
        "directive",
        "manual",
        "Elena Vance",
        "Quarterly",
        "Inspect signed EDGC charter, quorum minutes, and quarterly governance attestation records.",
        "A01",
        "governance",
        "Evaluate",
        "active",
        "effective",
        "1.2",
        "Elena Vance",
        "Marcus Chen",
    ),
    (
        "CTL-GOV-02",
        "Domain Data Ownership, Stewardship & RACI Accountability Gate",
        "Require every EDP domain, catalog schema, and curated data product to designate an accountable 1st-Line Data Owner and Data Steward before production promotion.",
        "preventive",
        "automated",
        "Priya Nair",
        "Continuous",
        "Verify catalog promotion gate blocks assets lacking owner/steward tags; reconcile domain stewardship matrix.",
        "A02",
        "governance",
        "Stewardship",
        "active",
        "effective",
        "1.4",
        "Priya Nair",
        "Marcus Chen",
    ),
    (
        "CTL-GOV-03",
        "EDP Architecture Review Board (ARB) & Reference Pattern Gate",
        "Mandate formal ARB design sign-off for all new EDP domains, medallion zone patterns, external connectors, and cross-region storage allocations.",
        "preventive",
        "semi-automated",
        "Priya Nair",
        "Per Change",
        "Audit ARB approval tickets against newly deployed production workspaces and storage locations.",
        "A02",
        "governance",
        "Architecture",
        "active",
        "effective",
        "1.1",
        "Priya Nair",
        "Marcus Chen",
    ),
    (
        "CTL-GOV-04",
        "Certified Data Product Contract & Business Glossary Sign-Off",
        "Require certified business glossary definitions, SLA targets, quality thresholds, and consumer data contracts prior to publishing datasets as Enterprise Data Products.",
        "preventive",
        "semi-automated",
        "Elena Vance",
        "Per Release",
        "Sample certified data products for published data contracts, SLA metadata, and glossary term approval.",
        "A08",
        "governance",
        "Direct",
        "active",
        "effective",
        "1.0",
        "Elena Vance",
        "Marcus Chen",
    ),
    (
        "CTL-GOV-05",
        "Cross-Domain & External Data Sharing Governance Agreement Gate",
        "Block cross-domain Delta Sharing or external partner data exports lacking an approved Data Sharing Agreement (DSA/DPA), purpose binding, and expiry date.",
        "preventive",
        "automated",
        "Marcus Chen",
        "Continuous",
        "Evaluate data sharing grant gate logs against active DSA/DPA register and verify expired shares auto-revoke.",
        "A01",
        "governance",
        "Data Sharing",
        "active",
        "effective",
        "1.3",
        "Marcus Chen",
        "Elena Vance",
    ),
    (
        "CTL-GOV-06",
        "Metadata Stewardship SLA & Data Retention Disposition Governance",
        "Enforce 24-hour metadata stewardship remediation SLAs for unclassified assets and governed approval workflows for archival, legal hold, and retention disposition.",
        "detective",
        "automated",
        "Dr. Henrik Lind",
        "Daily",
        "Audit unclassified staging assets, legal hold overrides, and overdue retention disposition tickets.",
        "A07",
        "governance",
        "Lifecycle",
        "active",
        "partially_effective",
        "1.1",
        "Dr. Henrik Lind",
        "Marcus Chen",
    ),
    (
        "CTL-GOV-07",
        "AI & Context Layer Governance Board Use-Case Intake & Approval",
        "Require AI & Context Governance Board review of risk tiering, training provenance, RAG allowlists, and human-oversight design before deploying AI/GenAI workloads.",
        "preventive",
        "semi-automated",
        "Marcus Chen",
        "Per Release",
        "Reconcile production AI models and RAG vector indexes against approved AICGB intake decisions.",
        "A09",
        "governance",
        "AI Governance",
        "active",
        "effective",
        "1.5",
        "Marcus Chen",
        "Elena Vance",
    ),
    (
        "CTL-GOV-08",
        "Change Advisory Board (CAB) & EDP Schema Governance Sign-Off",
        "Require dual-line CAB approval and downstream lineage blast-radius attestation for breaking schema changes affecting regulatory reporting or High-Risk AI marts.",
        "preventive",
        "automated",
        "Priya Nair",
        "Per Commit",
        "Verify CI/CD CAB approval checks and lineage impact attachments for production schema deployments.",
        "A10",
        "governance",
        "Monitor",
        "active",
        "effective",
        "1.2",
        "Priya Nair",
        "Marcus Chen",
    ),
]

EDP_GOV_MAPPINGS: list[tuple[str, str, str, str]] = [
    ("CTL-GOV-01", "OBL-012", "full", "Implements ISO/IEC 38505-1:2026 governing-body Evaluate-Direct-Monitor accountability"),
    ("CTL-GOV-01", "OBL-010", "full", "Satisfies NIST CSF 2.0 GV.OC & NIST AI RMF GOVERN 1.1 oversight"),
    ("CTL-GOV-02", "OBL-012", "full", "Establishes ISO/IEC 38505-1 Clause 5.2 accountable domain ownership & stewardship"),
    ("CTL-GOV-02", "OBL-015", "full", "Enforces internal EDP catalog ownership & classification mandate"),
    ("CTL-GOV-03", "OBL-008", "full", "Implements BCBS 239 Principles 1–2 governance and data architecture oversight"),
    ("CTL-GOV-03", "OBL-012", "partial", "Directs enterprise data architecture standards across A01–A10"),
    ("CTL-GOV-04", "OBL-012", "full", "Governs data product contracts, business definitions, and quality accountability"),
    ("CTL-GOV-04", "OBL-010", "partial", "Supports NIST AI RMF MAP 1.1 context and intended-use documentation"),
    ("CTL-GOV-05", "OBL-013", "full", "Enforces DPA/DSA governance terms prior to external or cross-domain data sharing"),
    ("CTL-GOV-05", "OBL-001", "partial", "Verifies lawful purpose binding prior to data sharing enablement"),
    ("CTL-GOV-06", "OBL-004", "full", "Governs storage limitation disposition, RoPA stewardship, and legal holds"),
    ("CTL-GOV-06", "OBL-012", "partial", "Monitors lifecycle disposal accountability per ISO/IEC 38505-1 Clause 6"),
    ("CTL-GOV-07", "OBL-005", "full", "Governs High-Risk AI dataset intake and EU AI Act Art. 10 data governance"),
    ("CTL-GOV-07", "OBL-009", "full", "Implements ISO/IEC 42001 Clause 5.1 AI leadership & governance oversight"),
    ("CTL-GOV-08", "OBL-011", "full", "Enforces COSO ICIF Principle 9 & SOX 404 change governance segregation"),
    ("CTL-GOV-08", "OBL-008", "partial", "Protects BCBS 239 regulatory reporting marts from unapproved breaking changes"),
]

EDP_GOV_FW_REFS: list[tuple[str, str, str, str, str]] = [
    ("CTL-GOV-01", "ISO/IEC 38505-1:2026", "Clause 5.1 (Evaluate)", "Governing-body charter, strategy & accountability", "https://www.iso.org/standard/87195.html"),
    ("CTL-GOV-01", "NIST CSF 2.0", "GV.OC-01 / GV.RM-01", "Organizational context & risk management governance", "https://www.nist.gov/cyberframework"),
    ("CTL-GOV-02", "ISO/IEC 38505-1:2026", "Clause 5.2 (Accountability)", "Domain data owner & steward RACI accountability", "https://www.iso.org/standard/87195.html"),
    ("CTL-GOV-02", "DAMA-DMBOK v2", "Ch. 3 Data Governance", "Operating model & stewardship accountability", "https://www.dama.org/"),
    ("CTL-GOV-03", "BCBS 239", "Principles 1 & 2", "Governance and data architecture & IT infrastructure", "https://www.bis.org/"),
    ("CTL-GOV-04", "ISO/IEC 38505-1:2026", "Clause 6.2 (Direct)", "Data product standards, contracts & business glossary", "https://www.iso.org/standard/87195.html"),
    ("CTL-GOV-05", "ISO/IEC 38505-1:2026", "Clause 6.3 (Distribute)", "Governed internal & external data sharing agreements", "https://www.iso.org/standard/87195.html"),
    ("CTL-GOV-06", "ISO/IEC 38505-1:2026", "Clause 6.4 (Dispose)", "Metadata stewardship SLA & retention disposition", "https://www.iso.org/standard/87195.html"),
    ("CTL-GOV-07", "ISO/IEC 42001:2023", "Clause 5.1 & Annex A.2", "AI leadership governance & use-case intake board", "https://www.iso.org/standard/81230.html"),
    ("CTL-GOV-07", "NIST AI RMF 1.0", "GOVERN 1.2 / 2.1", "AI governance roles, boards & oversight processes", "https://airc.nist.gov/"),
    ("CTL-GOV-08", "COSO ICIF", "Principle 9 & 11", "Change advisory board & schema governance controls", "https://www.coso.org/"),
]


def seed_edp_governance(conn: sqlite3.Connection, now: str) -> None:
    """Idempotently seed EDP Governance Controls, Councils, Domains & Decisions."""
    # 1. Seed the 8 EDP Governance Controls if not yet present
    existing_gov_ctls = conn.execute(
        "SELECT COUNT(*) AS c FROM controls WHERE control_category = 'governance'"
    ).fetchone()["c"]
    if existing_gov_ctls == 0:
        created_at = utc_offset_iso(days=-55)
        tested_at = utc_offset_iso(hours=-6)
        for row in EDP_GOVERNANCE_CONTROLS:
            conn.execute(
                """INSERT OR IGNORE INTO controls (
                       id, title, objective, nature, automation_level, owner, frequency,
                       test_procedure, platform_area, control_category, governance_pillar,
                       status, effectiveness, version, approved_by_owner,
                       approved_by_second_line, last_tested_at, created_at, updated_at
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (*row, tested_at, created_at, now),
            )
        for m in EDP_GOV_MAPPINGS:
            conn.execute(
                """INSERT OR IGNORE INTO control_obligation_map
                   (control_id, obligation_id, coverage, rationale) VALUES (?, ?, ?, ?)""",
                m,
            )
        for ref in EDP_GOV_FW_REFS:
            exists = conn.execute(
                "SELECT 1 FROM framework_refs WHERE control_id = ? AND framework = ? AND clause_id = ?",
                (ref[0], ref[1], ref[2]),
            ).fetchone()
            if not exists:
                conn.execute(
                    """INSERT INTO framework_refs (control_id, framework, clause_id, title, link)
                       VALUES (?, ?, ?, ?, ?)""",
                    ref,
                )

    # 2. Seed EDP Governance Councils
    if conn.execute("SELECT COUNT(*) AS c FROM edp_governance_councils").fetchone()["c"] == 0:
        councils = [
            (
                "GOV-CNC-01",
                "EDGC",
                "Enterprise Data Governance Council",
                "Sets enterprise data strategy, approves ISO/IEC 38505-1 policies, oversees risk appetite thresholds, and ratifies cross-domain stewardship charters.",
                "Elena Vance",
                "Monthly",
                "Chair + 2nd Line Compliance + >= 3 Domain Owners",
                "Enterprise-Wide (A01–A10)",
                json.dumps(["Elena Vance", "Marcus Chen", "Priya Nair", "Dr. Henrik Lind"]),
                utc_offset_iso(days=-12),
                utc_offset_iso(days=18),
                "active",
            ),
            (
                "GOV-CNC-02",
                "AICGB",
                "AI & Context Layer Governance Board",
                "Approves High-Risk AI use cases (EU AI Act Annex III), RAG vector source allowlists, GenAI DLP thresholds, and bias examination gates.",
                "Marcus Chen",
                "Bi-Weekly",
                "Chair + DPO + AI Lead + 1st-Line Domain Owner",
                "A05 Data Quality, A09 Context Layer (AI)",
                json.dumps(["Marcus Chen", "Elena Vance", "Priya Nair", "David Kim", "Dr. Henrik Lind"]),
                utc_offset_iso(days=-5),
                utc_offset_iso(days=9),
                "active",
            ),
            (
                "GOV-CNC-03",
                "EDP-ARB",
                "EDP Architecture & Standards Review Board",
                "Enforces medallion zone reference architecture, data residency locks, schema contract standards, and CI/CD breaking-change CAB sign-offs.",
                "Priya Nair",
                "Weekly",
                "Chair + Platform Architect + Security/Compliance Rep",
                "A01 Platform, A02 Architecture, A03–A04, A10 Modeling",
                json.dumps(["Priya Nair", "David Kim", "Liam O'Connor", "Marcus Chen"]),
                utc_offset_iso(days=-3),
                utc_offset_iso(days=4),
                "active",
            ),
            (
                "GOV-CNC-04",
                "DSG",
                "Data Stewardship & Privacy Guild",
                "Operates business glossary certification, metadata auto-classification SLAs, GDPR Art. 30 RoPA reviews, and automated retention disposition.",
                "Dr. Henrik Lind",
                "Bi-Weekly",
                "DPO + >= 2 Domain Data Stewards",
                "A06 Lineage, A07 Metadata & RoPA, A08 Business Context",
                json.dumps(["Dr. Henrik Lind", "Ananya Rao", "Liam O'Connor", "Priya Nair"]),
                utc_offset_iso(days=-7),
                utc_offset_iso(days=7),
                "active",
            ),
        ]
        for c in councils:
            conn.execute(
                """INSERT INTO edp_governance_councils (
                       id, code, name, mandate, chair, cadence, quorum_rule, edp_scope,
                       members_json, last_session_at, next_session_at, status, created_at, updated_at
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (*c, utc_offset_iso(days=-90), now),
            )

    # 3. Seed EDP Governance Domains
    if conn.execute("SELECT COUNT(*) AS c FROM edp_governance_domains").fetchone()["c"] == 0:
        domains = [
            (
                "DOM-001",
                "Customer 360",
                "Elena Vance",
                "Priya Nair",
                "Ananya Rao",
                "Dr. Henrik Lind",
                "A01, A03, A07, A08",
                "certified",
                24,
                4,
                utc_offset_iso(days=-14),
                "Core EU customer lakehouse domain. Active retention cleanup tracked under ISS-002 for legacy_campaign_leads_2021.",
            ),
            (
                "DOM-002",
                "AI Credit & Fraud",
                "Elena Vance",
                "Priya Nair",
                "David Kim",
                "Marcus Chen",
                "A05, A06, A09",
                "certified",
                12,
                3,
                utc_offset_iso(days=-10),
                "EU AI Act Annex III credit underwriting feature store and XGBoost v4 model. Bias re-audit scheduled.",
            ),
            (
                "DOM-003",
                "Finance & Risk",
                "Elena Vance",
                "Elena Vance",
                "Liam O'Connor",
                "Marcus Chen",
                "A03, A04, A06, A10",
                "certified",
                12,
                5,
                utc_offset_iso(days=-8),
                "BCBS 239 risk aggregation and SOX 404 curated marts with 99.94% reconciliation integrity.",
            ),
            (
                "DOM-004",
                "Enterprise GenAI RAG",
                "Elena Vance",
                "Priya Nair",
                "David Kim",
                "Marcus Chen",
                "A01, A08, A09",
                "certified",
                12,
                2,
                utc_offset_iso(days=-5),
                "Governed enterprise vector index and GenAI gateway with prompt DLP quarantine and 180-day logging.",
            ),
            (
                "DOM-005",
                "Healthcare Claims",
                "Elena Vance",
                "Dr. Henrik Lind",
                "Ananya Rao",
                "Dr. Henrik Lind",
                "A01, A03, A07",
                "provisional",
                24,
                2,
                utc_offset_iso(days=-21),
                "US HIPAA BAA PHI analytics domain; provisional pending Q4 annual KMS key rotation attestation.",
            ),
            (
                "DOM-006",
                "HR Analytics",
                "Elena Vance",
                "Unassigned",
                "Unassigned",
                "Dr. Henrik Lind",
                "A07, A09",
                "at_risk",
                24,
                1,
                None,
                "Flagged at_risk: sandbox staging table unapproved_hr_export_tmp (AST-010) lacks accountable owner and steward.",
            ),
        ]
        for d in domains:
            conn.execute(
                """INSERT INTO edp_governance_domains (
                       id, domain_name, executive_sponsor, data_owner, data_steward, compliance_liaison,
                       edp_areas, certification_status, stewardship_sla_hours, data_products_count,
                       last_attested_at, notes, updated_at
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (*d, now),
            )

    # 4. Seed EDP Governance Board Decisions
    if conn.execute("SELECT COUNT(*) AS c FROM edp_governance_decisions").fetchone()["c"] == 0:
        decisions = [
            (
                "DEC-001",
                "GOV-CNC-01",
                "Adopt ISO/IEC 38505-1:2026 Ed. 2 Evaluate-Direct-Monitor Control Baseline",
                "Policy Charter",
                "A01",
                "Elena Vance",
                "approved",
                utc_offset_date(-20),
                "Mandated 8 core EDP Governance Controls (CTL-GOV-01..08) with quarterly EDGC attestation across all 10 EDP areas.",
            ),
            (
                "DEC-002",
                "GOV-CNC-02",
                "Approve Enterprise Policy RAG Vector Index with Mandatory Entitlement ACLs",
                "AI Model Gate",
                "A09",
                "Marcus Chen",
                "approved",
                utc_offset_date(-14),
                "Approved AST-006 & AST-007 for production under POL-004 allowlist and POL-007 DLP quarantine.",
            ),
            (
                "DEC-003",
                "GOV-CNC-03",
                "Enforce EU-West / EU-Central Storage Lock for All GDPR Customer 360 Zones",
                "Standard Approval",
                "A02",
                "Priya Nair",
                "approved",
                utc_offset_date(-11),
                "Activated POL-006 residency lock across raw, curated, and consumption zones to satisfy CloudLake DPA Schedule 4.",
            ),
            (
                "DEC-004",
                "GOV-CNC-04",
                "Escalate HR Analytics Domain (AST-010) to At-Risk Until Owner & Steward Assigned",
                "Domain Certification",
                "A07",
                "Dr. Henrik Lind",
                "in_review",
                utc_offset_date(-3),
                "Unclassified Special Category export blocked from RAG ingestion; 24-hour remediation SLA issued to HR VP.",
            ),
            (
                "DEC-005",
                "GOV-CNC-03",
                "Mandate Automated Lineage Blast-Radius Report on All Breaking Schema PRs",
                "Standard Approval",
                "A10",
                "Priya Nair",
                "approved",
                utc_offset_date(-7),
                "Bound CTL-GOV-08 CAB sign-off to CI/CD schema linter POL-005 for Finance & AI Credit gold marts.",
            ),
        ]
        for dec in decisions:
            conn.execute(
                """INSERT INTO edp_governance_decisions (
                       id, council_id, title, decision_type, edp_area, owner,
                       status, effective_date, rationale, created_at
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (*dec, utc_offset_iso(days=-10)),
            )

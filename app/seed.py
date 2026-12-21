"""Comprehensive Enterprise Seed Data for AssureIQ EDP Compliance Platform.

Grounded directly in EDP_Compliance_Platform_Requirements.md (As of 21 Dec 2026):
- M01 Obligations (regulatory, standard, contractual, internal) + Applicability + Contracts
- M02 Controls mapped many-to-many (including intentional coverage gaps & orphan control for RPT-02)
- M03 Machine-readable Policies & M04 Gate Decisions across all 5 enforcement points
- M05 Control Tests (ongoing + separate)
- M06 NIST SP 800-55v1 Measures (all 4 types) + 6-month historical time series
- M07 Tamper-evident SHA-256 Evidence (including 6-month AI Act log retention & 2 stale items)
- M08 Exceptions & Waivers (approved, pending, expiring, expired)
- M09 Issues & Remediation (open, in_progress, pending_retest, overdue, closed)
- M10 Risks & KRIs (green, yellow, red)
- M11 Incidents with live 72-hour GDPR Art. 33 breach clock
- M12 Board Reports
- M13 Separate 3rd-Line Auditor Findings
- M14 CSF 2.0 Maturity Assessments across A01–A10
- M15 Immutable Hash-Chained Audit Log
- A01–A10 Assets, RoPA, Lineage DAG, and all 45 EDP Area Elements
- INT-01..INT-14 Enterprise Integrations
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone

from app.db import append_audit_log, get_conn, init_db, sha256_hex


def _iso_offset(hours: float = 0, days: float = 0) -> str:
    dt = datetime.now(timezone.utc) + timedelta(days=days, hours=hours)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _date_offset(days: int = 0) -> str:
    dt = datetime.now(timezone.utc) + timedelta(days=days)
    return dt.strftime("%Y-%m-%d")


def seed_database(force: bool = False) -> None:
    init_db()
    conn = get_conn()
    try:
        existing = conn.execute("SELECT COUNT(*) AS c FROM obligations").fetchone()["c"]
        if existing > 0 and not force:
            return
        if force:
            tables = [
                "board_reports", "integrations", "edp_area_elements", "auditor_findings",
                "audit_log", "maturity_assessments", "incidents", "risks_kris", "issues",
                "exceptions", "evidence", "control_tests", "measure_values", "measures",
                "ropa_activities", "lineage_edges", "assets", "gate_decisions", "policies",
                "framework_refs", "control_obligation_map", "controls", "contract_obligations",
                "applicability", "obligation_versions", "obligations",
            ]
            for t in tables:
                conn.execute(f"DELETE FROM {t}")

        now = _iso_offset(0)

        # ------------------------------------------------------------------
        # 1. M01 OBLIGATIONS REGISTER
        # ------------------------------------------------------------------
        obligations = [
            ("OBL-001", "GDPR Lawfulness, Purpose Limitation & Data Minimisation", "Regulation (EU) 2016/679 (GDPR)", "Art. 5(1)(a)-(c), Art. 5(2)", "regulatory", "EU / EEA", "2018-05-25", None, "Personal data across Customer, HR, and Analytics domains; Role: Controller", "Marcus Chen", "2.0", "active", "Personal data processed lawfully, collected for explicit purposes, minimised, and demonstrable with evidence.", "Updated purpose-tag verification criteria for GenAI consumption."),
            ("OBL-002", "GDPR Security of Processing & Data Protection by Design", "Regulation (EU) 2016/679 (GDPR)", "Art. 25, Art. 32(1)(a)-(d)", "regulatory", "EU / EEA", "2018-05-25", None, "All EDP storage, compute, and consumption layers holding personal data", "Marcus Chen", "1.4", "active", "Pseudonymisation, encryption, least-privilege ABAC, resilience, and regular effectiveness testing.", ""),
            ("OBL-003", "GDPR Personal Data Breach Notification (72-Hour Clock)", "Regulation (EU) 2016/679 (GDPR)", "Art. 33, Art. 34", "regulatory", "EU / EEA", "2018-05-25", None, "All EU/EEA personal data assets; Controller role", "Dr. Henrik Lind", "1.1", "active", "Notify supervisory authority without undue delay and within 72 hours of awareness where feasible.", ""),
            ("OBL-004", "GDPR Records of Processing Activities & Storage Limitation", "Regulation (EU) 2016/679 (GDPR)", "Art. 5(1)(e), Art. 30", "regulatory", "EU / EEA", "2018-05-25", None, "All personal data tables and analytical pipelines", "Dr. Henrik Lind", "1.2", "active", "Maintain RoPA linked to catalog datasets and enforce storage limitation retention deletions.", ""),
            ("OBL-005", "EU AI Act Data & Data Governance for High-Risk AI", "Regulation (EU) 2024/1689 (amended by Reg. 2026/1744)", "Art. 10(2)-(4), Art. 11", "regulatory", "EU / EEA", "2026-08-02", None, "Training, validation, test & RAG context datasets feeding High-Risk AI; Role: Provider / Deployer", "Marcus Chen", "2.1", "amended", "Data provenance, design choices, representativeness, bias examination, and documented assumptions.", "Amended by Digital Omnibus Reg. (EU) 2026/1744 (OJ L, 24 Jul 2026)."),
            ("OBL-006", "EU AI Act Record-Keeping & Six-Month Deployer Log Retention", "Regulation (EU) 2024/1689 (EU AI Act)", "Art. 12, Art. 26(6)", "regulatory", "EU / EEA", "2026-08-02", None, "High-risk AI systems and GenAI context gateways; Role: Deployer", "Marcus Chen", "1.0", "active", "Automatic event logging over system lifetime; deployers retain logs for at least 6 months (180 days).", ""),
            ("OBL-007", "India DPDP Act 2023 & Rules 2025 Consent & Breach Intimation", "DPDP Act 2023 & DPDP Rules 2025 (MeitY)", "Sec. 6, Sec. 8(6), Rules 2025", "regulatory", "India", "2025-11-14", None, "Digital personal data of Data Principals in India; Role: Data Fiduciary", "Dr. Henrik Lind", "1.1", "active", "Verifiable consent notice linkage, purpose tags, and prompt breach intimation to Board & Data Principals.", "Phased 18-month compliance window notified Nov 2025."),
            ("OBL-008", "BCBS 239 Risk Data Aggregation, Accuracy & Timeliness", "BCBS 239 Supervisory Principles", "Principles 2, 3, 4, 5, 6, 7", "regulatory", "Global (Banking)", "2016-01-01", None, "Finance & Risk reporting pipelines, aggregation models, stress runbooks", "Elena Vance", "1.3", "active", "Data architecture, accuracy & integrity reconciliation, completeness, timeliness SLAs, and stress adaptability.", ""),
            ("OBL-009", "ISO/IEC 42001:2023 AI Management System & Nonconformity", "ISO/IEC 42001:2023", "Clause 6.1, 8.4, 10.2, Annex A.7", "standard", "Global", "2023-12-18", None, "All AI/GenAI data pipelines and context layer services", "Marcus Chen", "1.0", "active", "Data management for AI systems, corrective action tracking for nonconformities, and continuous improvement.", ""),
            ("OBL-010", "NIST AI RMF 1.0 & CSF 2.0 Governance, Risk & Inventory", "NIST AI 100-1 & NIST CSWP 29", "GOVERN 1.1–2.3, MAP 1.1–4.1, GV.OC-03", "standard", "Global / US", "2024-02-26", None, "Enterprise Data Platform inventory, risk appetite, and AI use-case intake", "Elena Vance", "1.2", "active", "Maintain authoritative asset inventory, define risk tolerances, document intended context and knowledge limits.", ""),
            ("OBL-011", "COSO ICIF & GenAI Internal Control Framework", "COSO ICIF (2013) & COSO GenAI Guidance (2026)", "Principles 9–13, 16–17; GenAI Controls", "standard", "Global / US (SOX 404)", "2026-01-15", None, "Financial reporting data transformations, CI/CD segregation, GenAI prompt/output logging & DLP", "Marcus Chen", "2.0", "active", "Preventive/detective controls, segregation of duties, ongoing & separate evaluations, and GenAI prompt DLP.", ""),
            ("OBL-012", "ISO/IEC 38505-1:2026 Governance of Data Accountability", "ISO/IEC 38505-1:2026 (Ed. 2)", "Clauses 5–6 (Evaluate, Direct, Monitor)", "standard", "Global", "2026-08-20", None, "All EDP domains and certified data products", "Elena Vance", "2.0", "active", "Governing-body accountability for data collection, storage, reporting, deciding, distributing and disposing.", "Adopted Edition 2 (Aug 2026) replacing 2017 edition."),
            ("OBL-013", "Enterprise Cloud Data Processing Addendum (DPA) — CloudLake Corp", "Master DPA Schedule 4 (GDPR Art. 28)", "Clause 4.2, 6.1, 9.3", "contractual", "EU / US", "2025-03-01", _date_offset(42), "Customer & Transaction datasets hosted in EU-West Databricks/Lakehouse", "Marcus Chen", "1.0", "active", "EU data residency enforcement, sub-processor restriction, and 24-hour sub-processor breach notification.", ""),
            ("OBL-014", "HIPAA Business Associate Agreement — HealthAnalytics Partner", "45 CFR 164.504(e) BAA", "Sec. 2(b)-(e)", "contractual", "US", "2025-06-15", _date_offset(180), "PHI-tagged claims and clinical datasets", "Dr. Henrik Lind", "1.0", "active", "Safeguards for PHI, minimum necessary access, encryption at rest/transit, and breach reporting.", ""),
            ("OBL-015", "Internal Enterprise Data Classification & Masking Policy", "AssureIQ Policy POL-EDP-04", "Sections 3.1–5.4", "internal", "Global", "2026-01-01", None, "All EDP catalogs, non-production workspaces, and consumption views", "Elena Vance", "3.0", "active", "Mandatory classification before grant issuance and automatic dynamic masking of Restricted/PII columns.", ""),
            # Intentionally unmapped obligation to demonstrate M02 Coverage Gap detection (FR-007 / RPT-02)
            ("OBL-016", "EU AI Act Transparency & Synthetic Output Watermarking", "Regulation (EU) 2024/1689 (EU AI Act)", "Art. 50(1)-(4)", "regulatory", "EU / EEA", "2026-08-02", None, "Customer-facing GenAI assistants and synthetic content pipelines", "Marcus Chen", "1.0", "active", "Machine-readable marking of synthetic outputs and explicit user disclosure of AI interaction.", "Newly scoped — control mapping pending design."),
        ]
        for o in obligations:
            conn.execute(
                """INSERT INTO obligations (id, title, source_document, clause, obligation_type, jurisdiction,
                   effective_date, expiry_date, applicability_criteria, owner, version, status, summary,
                   amendment_notes, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (*o, _iso_offset(days=-90), now),
            )
            conn.execute(
                """INSERT INTO obligation_versions (obligation_id, version, change_summary, effective_date, changed_by, changed_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (o[0], o[10], o[13] or "Initial baseline adoption", o[6], o[9], _iso_offset(days=-15)),
            )

        # Applicability matrix (FR-002)
        applicability_rows = [
            ("APP-001", "OBL-001", "AssureIQ EU GmbH", "Customer 360", "Personal Data", "Controller", "Processes EU customer profiles for service delivery", "Dr. Henrik Lind"),
            ("APP-002", "OBL-002", "AssureIQ EU GmbH", "Customer 360", "Personal Data", "Controller", "Security controls required across lakehouse tables", "Marcus Chen"),
            ("APP-003", "OBL-003", "AssureIQ EU GmbH", "Customer 360", "Personal Data", "Controller", "72h notification mandate for EU data subjects", "Dr. Henrik Lind"),
            ("APP-004", "OBL-005", "AssureIQ EU GmbH", "AI Credit & Fraud", "Personal + Behavioral", "Provider / Deployer", "High-risk AI Annex III credit scoring model training data", "Marcus Chen"),
            ("APP-005", "OBL-006", "AssureIQ EU GmbH", "Enterprise GenAI RAG", "Internal + Personal", "Deployer", "Minimum 6-month automatic logging for high-risk AI", "Marcus Chen"),
            ("APP-006", "OBL-007", "AssureIQ India Pvt Ltd", "Retail Banking IN", "Personal Data", "Data Fiduciary", "India Data Principals under DPDP Act 2023 & Rules 2025", "Dr. Henrik Lind"),
            ("APP-007", "OBL-008", "AssureIQ Global Holdings", "Finance & Risk", "Financial Risk Data", "Regulated Bank", "BCBS 239 risk aggregation accuracy & timeliness", "Elena Vance"),
            ("APP-008", "OBL-014", "AssureIQ US Inc", "Healthcare Claims", "PHI", "Business Associate", "HIPAA BAA governs claims analytics pipeline", "Dr. Henrik Lind"),
            ("APP-009", "OBL-011", "AssureIQ US Inc", "Finance & Risk", "Financial Reporting", "SEC Registrant", "SOX 404 ICFR & COSO GenAI controls", "Elena Vance"),
            ("APP-010", "OBL-016", "AssureIQ EU GmbH", "Enterprise GenAI RAG", "Generated Content", "Deployer", "Art. 50 transparency obligations for GenAI assistant", "Marcus Chen"),
        ]
        for a in applicability_rows:
            conn.execute(
                """INSERT INTO applicability (id, obligation_id, legal_entity, domain, data_category, role, rationale, approver)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                a,
            )

        # Contract Obligations (FR-004)
        contracts = [
            ("CTR-001", "CloudLake Corp (Databricks/Lakehouse)", "DPA", "Art. 28 EU residency, sub-processor notice, encryption, 24h breach alert", "customer_profiles_curated, transactions_eu_gold", _date_offset(42), "Marcus Chen", "active"),
            ("CTR-002", "HealthAnalytics Partners LLC", "BAA", "45 CFR 164.504(e) PHI minimum necessary, encryption, 48h incident notice", "phi_claims_curated", _date_offset(180), "Dr. Henrik Lind", "active"),
            ("CTR-003", "EuroCredit Bureau AG", "DSA", "Purpose limitation strictly to credit underwriting; zero AI resale; 24-month retention", "credit_bureau_features_gold", _date_offset(19), "Priya Nair", "active"),
            ("CTR-004", "FinRisk Executive Analytics SLA", "SLA", "T+1 06:00 UTC risk aggregation delivery; 99.95% reconciliation accuracy", "bcbs_risk_agg_gold", _date_offset(290), "Priya Nair", "active"),
        ]
        for c in contracts:
            conn.execute(
                """INSERT INTO contract_obligations (id, counterparty, agreement_type, clauses, linked_datasets, expiry_date, owner, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                c,
            )

        # ------------------------------------------------------------------
        # 2. M02 CONTROL LIBRARY & MANY-TO-MANY MAPPING
        # ------------------------------------------------------------------
        controls = [
            ("CTL-A01-01", "Mandatory Asset Inventory & Owner Registration", "Ensure every data and AI asset is registered in Unity Catalog with accountable owner and classification before grants are issued.", "preventive", "automated", "Priya Nair", "Continuous", "Verify catalog grant gate rejects unregistered tables; reconcile nightly discovery scan.", "A01", "active", "effective", "1.3", "Priya Nair", "Marcus Chen", _iso_offset(hours=-4)),
            ("CTL-A01-02", "Attribute-Based Access Control (ABAC) & Least Privilege", "Enforce tag-driven row/column ABAC policies across all sensitive datasets and perform quarterly access reviews.", "preventive", "automated", "Priya Nair", "Continuous", "Evaluate Unity Catalog ABAC policy coverage and inspect quarterly access recertification records.", "A01", "active", "effective", "2.0", "Priya Nair", "Marcus Chen", _iso_offset(hours=-2)),
            ("CTL-A01-03", "Encryption at Rest/Transit & CI/CD Secret Scanning", "Guarantee AES-256 encryption, TLS 1.3 transport, and zero hardcoded secrets in pipeline repositories.", "preventive", "automated", "Priya Nair", "Daily", "Run cloud storage encryption config scan and CI/CD secret scanner audit.", "A01", "active", "effective", "1.1", "Priya Nair", "Marcus Chen", _iso_offset(hours=-12)),
            ("CTL-A01-04", "Immutable Audit Logging & 6-Month AI Deployer Retention", "Capture all catalog, pipeline, and AI gateway access events in SIEM with immutable retention >= 180 days.", "detective", "automated", "Priya Nair", "Continuous", "Verify audit log system tables export continuously and retention locks >= 180 days.", "A01", "active", "effective", "1.2", "Priya Nair", "Marcus Chen", _iso_offset(hours=-1)),
            ("CTL-A02-01", "Architecture Review Gate & Data Residency Enforcement", "Prevent personal data from landing outside approved legal jurisdictions (EU/IN/US) and enforce raw/curated/consumption zones.", "preventive", "semi-automated", "Priya Nair", "Per Change", "Validate region tags against storage location policies and verify architecture review sign-off.", "A02", "active", "effective", "1.1", "Priya Nair", "Marcus Chen", _iso_offset(days=-3)),
            ("CTL-A03-01", "Automated Dynamic Masking & Pseudonymisation by Tag", "Automatically mask PII, Special Category, and PHI columns in non-prod and consumption layers based on classification tags.", "preventive", "automated", "Priya Nair", "Continuous", "Simulate non-privileged user query on PII-tagged columns and verify masked output.", "A03", "active", "effective", "2.1", "Priya Nair", "Marcus Chen", _iso_offset(hours=-3)),
            ("CTL-A03-02", "Purpose Limitation Enforcement in Data Transformations", "Block downstream pipeline transformations or user queries accessing personal data outside its registered lawful purpose.", "preventive", "automated", "Dr. Henrik Lind", "Continuous", "Verify pipeline purpose tag check against Purpose Registry; inspect rejected requests.", "A03", "active", "partially_effective", "1.4", "Dr. Henrik Lind", "Marcus Chen", _iso_offset(hours=-6)),
            ("CTL-A03-03", "Source-to-Target Financial & Risk Reconciliation", "Reconcile row counts and monetary totals across BCBS 239 risk aggregation transformations within 0.01% tolerance.", "detective", "automated", "Priya Nair", "Daily", "Inspect automated reconciliation step logs for risk aggregation pipelines.", "A03", "active", "effective", "1.0", "Priya Nair", "Marcus Chen", _iso_offset(hours=-8)),
            ("CTL-A04-01", "Pipeline Quality Expectations Gate (Warn / Drop / Fail)", "Enforce automated data quality expectations at ingestion and curated layers, failing runs on critical rule breaches.", "preventive", "automated", "Priya Nair", "Continuous", "Inspect Lakeflow expectation event logs and verify critical failures halt downstream publishing.", "A04", "active", "deficient", "1.5", "Priya Nair", "Marcus Chen", _iso_offset(hours=-5)),
            ("CTL-A05-01", "AI Training Dataset Representativeness & Bias Gate", "Require statistical bias and representativeness examination before any dataset is approved for High-Risk AI training.", "preventive", "semi-automated", "Priya Nair", "Per Release", "Verify bias report attachment and 2nd-line approval prior to training pipeline unlock.", "A05", "review_required", "partially_effective", "1.2", "Priya Nair", "Marcus Chen", _iso_offset(days=-5)),
            ("CTL-A06-01", "Automated End-to-End Lineage & Provenance Capture", "Capture column-level lineage from external/internal source through transforms to BI reports, features, and AI models.", "detective", "automated", "Priya Nair", "Continuous", "Measure % critical assets with unbroken lineage graph and external dataset provenance intake.", "A06", "active", "effective", "1.3", "Priya Nair", "Marcus Chen", _iso_offset(hours=-7)),
            ("CTL-A07-01", "Auto-Classification, RoPA Linkage & Automated Retention", "Auto-classify sensitive columns, link personal-data assets to GDPR Art. 30 RoPA entries, and execute retention deletions.", "detective", "automated", "Dr. Henrik Lind", "Daily", "Reconcile PII tables against RoPA registry and check overdue retention deletion job logs.", "A07", "active", "deficient", "1.6", "Dr. Henrik Lind", "Marcus Chen", _iso_offset(hours=-9)),
            ("CTL-A08-01", "Business Glossary, Purpose Registry & AI Assumptions", "Mandate certified glossary definitions, lawful basis entries, and documented data assumptions for all AI and certified data products.", "directive", "manual", "Priya Nair", "Monthly", "Sample certified data products and AI datasheets for complete glossary & assumption metadata.", "A08", "active", "effective", "1.0", "Priya Nair", "Marcus Chen", _iso_offset(days=-11)),
            ("CTL-A09-01", "Context Layer Governed Source Allowlist & Access-Aware RAG", "Block unapproved sources from vector/RAG indexing and enforce user-level entitlement filtering at AI retrieval time.", "preventive", "automated", "Priya Nair", "Continuous", "Attempt indexing unapproved source and execute red-team cross-entitlement RAG retrieval tests.", "A09", "active", "effective", "2.0", "Priya Nair", "Marcus Chen", _iso_offset(hours=-2)),
            ("CTL-A09-02", "GenAI Gateway Prompt/Context Logging & DLP Leakage Filter", "Inspect prompts and outputs for Restricted/PII leakage via DLP filter and log masked interactions for >= 6 months.", "preventive", "automated", "Priya Nair", "Continuous", "Test DLP gateway with synthetic PII prompt payload and verify audit trace completeness.", "A09", "active", "effective", "1.4", "Priya Nair", "Marcus Chen", _iso_offset(hours=-1)),
            ("CTL-A10-01", "Schema Contract & Sensitive-Attribute CI/CD Linter", "Block breaking schema changes and unjustified personal/special-category columns in CI/CD before merge.", "preventive", "automated", "Priya Nair", "Per Commit", "Review CI/CD schema linter execution logs and verify breaking changes require lineage impact review.", "A10", "active", "effective", "1.1", "Priya Nair", "Marcus Chen", _iso_offset(hours=-10)),
            # Intentionally orphan control (no mapped obligation) to demonstrate RPT-02 coverage gap detection (FR-007)
            ("CTL-ORPH-01", "Legacy Mainframe CSV Archive Checksum Verification", "Verify SHA-256 checksum on monthly legacy mainframe CSV drop before cold archive.", "detective", "manual", "Priya Nair", "Monthly", "Review monthly archive checksum sign-off sheet.", "A01", "pending_approval", "not_tested", "0.9", "Priya Nair", None, None),
        ]
        for c in controls:
            conn.execute(
                """INSERT INTO controls (id, title, objective, nature, automation_level, owner, frequency,
                   test_procedure, platform_area, status, effectiveness, version, approved_by_owner,
                   approved_by_second_line, last_tested_at, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (*c, _iso_offset(days=-60), now),
            )

        # Control <-> Obligation Many-to-Many Mappings
        mappings = [
            ("CTL-A01-01", "OBL-010", "full", "Satisfies NIST AI RMF GOVERN 1.6 asset inventory"),
            ("CTL-A01-01", "OBL-012", "full", "Enforces ISO 38505-1 asset ownership accountability"),
            ("CTL-A01-01", "OBL-015", "full", "Enforces internal catalog registration policy"),
            ("CTL-A01-02", "OBL-002", "full", "Implements GDPR Art. 25 & 32 least privilege ABAC"),
            ("CTL-A01-02", "OBL-011", "full", "Implements COSO ICIF P11 technology access controls"),
            ("CTL-A01-02", "OBL-014", "full", "Implements HIPAA BAA minimum necessary PHI safeguards"),
            ("CTL-A01-03", "OBL-002", "full", "Satisfies GDPR Art. 32(1)(a) encryption"),
            ("CTL-A01-03", "OBL-014", "full", "Satisfies HIPAA BAA encryption at rest & in transit"),
            ("CTL-A01-04", "OBL-006", "full", "Satisfies EU AI Act Art. 12 & 26(6) 6-month log retention"),
            ("CTL-A01-04", "OBL-011", "full", "Satisfies COSO auditability & general IT controls"),
            ("CTL-A02-01", "OBL-002", "partial", "Enforces privacy-by-design zone architecture"),
            ("CTL-A02-01", "OBL-008", "full", "Satisfies BCBS 239 Principle 2 architecture standards"),
            ("CTL-A02-01", "OBL-013", "full", "Enforces CloudLake DPA EU data residency clause"),
            ("CTL-A03-01", "OBL-002", "full", "Satisfies GDPR Art. 32(1)(a) pseudonymisation & masking"),
            ("CTL-A03-01", "OBL-015", "full", "Directly enforces internal masking policy POL-EDP-04"),
            ("CTL-A03-02", "OBL-001", "full", "Enforces GDPR Art. 5(1)(b)-(c) purpose limitation & minimisation"),
            ("CTL-A03-02", "OBL-007", "full", "Enforces India DPDP consent purpose binding"),
            ("CTL-A03-03", "OBL-008", "full", "Satisfies BCBS 239 Principle 3 accuracy & integrity"),
            ("CTL-A04-01", "OBL-005", "partial", "Enforces EU AI Act Art. 10(3) data quality criteria"),
            ("CTL-A04-01", "OBL-008", "full", "Enforces BCBS 239 completeness & timeliness quality gates"),
            ("CTL-A05-01", "OBL-005", "full", "Satisfies EU AI Act Art. 10(2)(f)-(h) representativeness & bias check"),
            ("CTL-A05-01", "OBL-009", "full", "Aligns with ISO/IEC 42001 Annex A.7 AI data quality"),
            ("CTL-A06-01", "OBL-005", "full", "Satisfies EU AI Act Art. 10(2)(b) origin & provenance"),
            ("CTL-A06-01", "OBL-008", "full", "Enables BCBS 239 regulatory figure traceability"),
            ("CTL-A07-01", "OBL-004", "full", "Satisfies GDPR Art. 30 RoPA linkage & Art. 5(1)(e) retention"),
            ("CTL-A07-01", "OBL-003", "partial", "Supports rapid scoping of personal data during breaches"),
            ("CTL-A08-01", "OBL-001", "partial", "Documents lawful basis & explicit business purposes"),
            ("CTL-A08-01", "OBL-005", "partial", "Documents EU AI Act Art. 10(2)(d) data assumptions"),
            ("CTL-A08-01", "OBL-010", "full", "Satisfies NIST AI RMF MAP 1.1–1.4 context documentation"),
            ("CTL-A09-01", "OBL-005", "full", "Governs context data feeding AI/RAG pipelines"),
            ("CTL-A09-01", "OBL-009", "full", "Implements ISO 42001 data source & access controls for AI"),
            ("CTL-A09-01", "OBL-011", "full", "Implements COSO GenAI retrieval provenance & entitlement control"),
            ("CTL-A09-02", "OBL-006", "full", "Captures EU AI Act Art. 12 & 26(6) GenAI interaction logs"),
            ("CTL-A09-02", "OBL-011", "full", "Implements COSO GenAI prompt/output DLP & leakage prevention"),
            ("CTL-A10-01", "OBL-001", "partial", "Prevents unjustified personal attributes during schema modeling"),
            ("CTL-A10-01", "OBL-011", "full", "Satisfies COSO ICIF P9 change impact & contract control"),
        ]
        for m in mappings:
            conn.execute(
                "INSERT INTO control_obligation_map (control_id, obligation_id, coverage, rationale) VALUES (?, ?, ?, ?)",
                m,
            )

        # Framework References (FR-008)
        fw_refs = [
            ("CTL-A01-01", "NIST AI RMF 1.0", "GOVERN 1.6", "Mechanisms for inventory of AI & data systems", "https://airc.nist.gov/"),
            ("CTL-A01-01", "ISO/IEC 38505-1:2026", "Clause 5.2", "Accountability for data assets", "https://www.iso.org/standard/87195.html"),
            ("CTL-A01-02", "GDPR", "Art. 32 / Art. 25", "Security of processing & protection by default", "https://eur-lex.europa.eu/"),
            ("CTL-A01-04", "EU AI Act", "Art. 12 / Art. 26(6)", "Automatic record-keeping & 6-month retention", "https://eur-lex.europa.eu/"),
            ("CTL-A03-01", "GDPR", "Art. 32(1)(a)", "Pseudonymisation and dynamic masking", "https://eur-lex.europa.eu/"),
            ("CTL-A03-02", "GDPR", "Art. 5(1)(b)-(c)", "Purpose limitation & data minimisation", "https://eur-lex.europa.eu/"),
            ("CTL-A04-01", "BCBS 239", "Principles 3-5", "Accuracy, completeness, timeliness gates", "https://www.bis.org/"),
            ("CTL-A05-01", "EU AI Act", "Art. 10(2)(f)-(h)", "Bias examination & representativeness", "https://eur-lex.europa.eu/"),
            ("CTL-A06-01", "EU AI Act", "Art. 10(2)(b)", "Data origin & provenance lineage", "https://eur-lex.europa.eu/"),
            ("CTL-A07-01", "GDPR", "Art. 30 & Art. 5(1)(e)", "RoPA linkage & storage limitation", "https://eur-lex.europa.eu/"),
            ("CTL-A09-01", "OWASP LLM 2026", "LLM02 / LLM08 / LLM09", "Sensitive disclosure & vector access control", "https://genai.owasp.org/"),
            ("CTL-A09-02", "COSO GenAI 2026", "Control Activity 4.2", "Prompt/output logging & DLP gateway", "https://www.coso.org/"),
            ("CTL-A10-01", "COSO ICIF", "Principle 9", "Change assessment & schema contracts", "https://www.coso.org/"),
        ]
        for ref in fw_refs:
            conn.execute(
                "INSERT INTO framework_refs (control_id, framework, clause_id, title, link) VALUES (?, ?, ?, ?, ?)",
                ref,
            )

        # ------------------------------------------------------------------
        # 3. M03 POLICIES (POLICY-AS-CODE) & M04 GATE DECISIONS
        # ------------------------------------------------------------------
        policies = [
            (
                "POL-001", "PII Dynamic Masking on Non-Privileged Access", "CTL-A03-01", "OPA/Rego",
                "package edp.masking\ndefault allow_raw = false\nallow_raw { input.classification != \"PII\" }\nallow_raw { input.role in {\"dpo\", \"privileged_etl\"} }\naction = \"MASK\" { not allow_raw }",
                json.dumps({"rule_type": "masking", "sensitive_tags": ["PII", "Special Category", "PHI"], "allowed_roles": ["dpo", "privileged_etl"]}),
                "2.1", "Catalog / Grants", "block", "enforced", _iso_offset(hours=-1),
            ),
            (
                "POL-002", "Purpose Limitation Tag Verification", "CTL-A03-02", "OPA/Rego",
                "package edp.purpose\ndefault allow = false\nallow { input.requested_purpose in input.asset_allowed_purposes }\ndeny_reason = \"Purpose mismatch against GDPR Art. 5(1)(b) registry\" { not allow }",
                json.dumps({"rule_type": "purpose_check", "require_purpose_match": True}),
                "1.4", "Catalog / Grants, Data Sharing", "block", "enforced", _iso_offset(hours=-2),
            ),
            (
                "POL-003", "Pipeline Critical Data Quality Gate", "CTL-A04-01", "Lakeflow Expectations",
                "EXPECT critical_null_rate <= 0.001 ON VIOLATION FAIL UPDATE;\nEXPECT schema_drift == 0 ON VIOLATION FAIL UPDATE;\nEXPECT non_critical_format >= 0.98 ON VIOLATION WARN;",
                json.dumps({"rule_type": "dq_gate", "critical_min_score": 99.0, "warn_min_score": 95.0}),
                "1.5", "Pipeline Orchestration", "block", "enforced", _iso_offset(hours=-1),
            ),
            (
                "POL-004", "AI Context Layer (RAG) Approved Source Allowlist", "CTL-A09-01", "OPA/Rego",
                "package edp.context_layer\ndefault allow_index = false\nallow_index { input.ai_context_approved == true; input.owner != \"\"; input.classification != \"Unclassified\" }",
                json.dumps({"rule_type": "context_allowlist", "require_approved_source": True}),
                "2.0", "AI / Context Ingestion", "block", "enforced", _iso_offset(hours=-1),
            ),
            (
                "POL-005", "CI/CD Schema Contract & Breaking Change Gate", "CTL-A10-01", "Schema Linter YAML",
                "rules:\n  - id: no-breaking-drop\n    severity: block\n    check: downstream_consumers == 0 or contract_version_bumped\n  - id: no-unjustified-pii\n    severity: block",
                json.dumps({"rule_type": "schema_contract", "block_breaking": True}),
                "1.1", "CI/CD (Pipelines & Schemas)", "block", "enforced", _iso_offset(hours=-3),
            ),
            (
                "POL-006", "EU Data Residency Transfer Lock", "CTL-A02-01", "OPA/Rego",
                "package edp.residency\ndefault allow_transfer = false\nallow_transfer { input.source_region == input.target_region }\nallow_transfer { input.source_region == \"EU-West\" ; input.target_region == \"EU-Central\" }",
                json.dumps({"rule_type": "residency", "permitted_eu_regions": ["EU-West", "EU-Central"]}),
                "1.2", "Data Sharing, Catalog / Grants", "block", "enforced", _iso_offset(hours=-4),
            ),
            (
                "POL-007", "GenAI Gateway Prompt & Output PII DLP Filter", "CTL-A09-02", "Gateway DLP Rego",
                "package edp.genai_dlp\ndefault allow = true\nblock { contains_unmasked_pii(input.prompt) }\nblock { contains_restricted_secret(input.output) }",
                json.dumps({"rule_type": "genai_dlp", "blocked_patterns": ["SSN", "IBAN", "SECRET_KEY", "UNMASKED_PII"]}),
                "1.4", "AI / Context Ingestion", "quarantine", "enforced", _iso_offset(hours=-1),
            ),
        ]
        for p in policies:
            conn.execute(
                """INSERT INTO policies (id, name, control_id, rule_language, rule_definition, rule_json, version,
                   enforcement_points, severity, status, last_evaluated_at, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (*p, _iso_offset(days=-45)),
            )

        # ------------------------------------------------------------------
        # 4. A01-A10 ASSETS, LINEAGE DAG & RoPA
        # ------------------------------------------------------------------
        ropa = [
            ("ROPA-001", "EU Customer Onboarding & Servicing", "Contract performance, Fraud prevention", "GDPR Art. 6(1)(b) Contract", "Retail Customers (EU)", "Name, Email, Address, KYC ID", "Core Banking, CRM, Support", "EU-West only (No 3rd country transfer)", "7 years post-account closure", "ABAC, Dynamic Masking, AES-256", "AST-001, AST-002", "completed"),
            ("ROPA-002", "High-Risk AI Credit Underwriting", "Automated credit risk scoring", "GDPR Art. 6(1)(a) Explicit Consent + Art. 22 Safeguards", "Loan Applicants (EU)", "Financial history, Income, Bureau score", "Credit Risk Engine, Internal Audit", "EU-West only", "5 years", "Bias Gate, Lineage Provenance, 6m+ Logs", "AST-003, AST-004", "completed"),
            ("ROPA-003", "Enterprise GenAI Policy & Customer Support Assistant", "Internal knowledge retrieval (RAG)", "GDPR Art. 6(1)(f) Legitimate Interest", "Employees & Anonymised Support Cases", "Pseudonymised tickets, Policy docs", "Internal Analysts via GenAI Gateway", "EU-Central / US-East (Standard Contractual Clauses)", "180 days prompt/output logs", "Access-Aware RAG, DLP Filter, Allowlist", "AST-006, AST-007", "completed"),
            ("ROPA-004", "US Healthcare Claims Analytics", "Claims adjudication & fraud analytics", "HIPAA BAA 45 CFR 164.504(e)", "Insured Patients (US)", "PHI, Diagnosis codes, Claim amounts", "HealthAnalytics Partner", "US-East only", "6 years", "PHI Masking, Dedicated KMS Key, ABAC", "AST-008", "completed"),
        ]
        for r in ropa:
            conn.execute(
                """INSERT INTO ropa_activities (id, name, purposes, legal_basis, data_subject_categories, data_categories,
                   recipients, transfers, retention_period, security_measures, linked_assets, dpia_status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                r,
            )

        assets = [
            ("AST-001", "urn:aiq:edp:table:prod.customer.customer_profiles_raw", "customer_profiles_raw", "Delta Table", "A01", "Customer 360", "Priya Nair", "Ananya Rao", "PII, Confidential", "contract_servicing, kyc_compliance", 2555, 0, 0, "EU-West", "raw", 1, 1, 98.4, 0, "ROPA-001"),
            ("AST-002", "urn:aiq:edp:table:prod.customer.customer_profiles_curated", "customer_profiles_curated", "Delta Table", "A03", "Customer 360", "Priya Nair", "Ananya Rao", "PII, Confidential", "contract_servicing, fraud_detection", 2555, 0, 0, "EU-West", "curated", 1, 1, 99.6, 0, "ROPA-001"),
            ("AST-003", "urn:aiq:edp:table:prod.ai_features.credit_bureau_features_gold", "credit_bureau_features_gold", "Feature Table", "A05", "AI Credit & Fraud", "Priya Nair", "David Kim", "PII, High-Risk AI Data", "credit_underwriting", 730, 0, 0, "EU-West", "consumption", 1, 1, 97.2, 1, "ROPA-002"),
            ("AST-004", "urn:aiq:edp:model:prod.ml.credit_risk_xgb_v4", "credit_risk_xgb_v4", "High-Risk AI Model", "A09", "AI Credit & Fraud", "Priya Nair", "David Kim", "High-Risk AI, EU AI Act Annex III", "credit_underwriting", 1825, 0, 0, "EU-West", "consumption", 1, 1, 99.1, 1, "ROPA-002"),
            ("AST-005", "urn:aiq:edp:table:prod.finance.bcbs_risk_agg_gold", "bcbs_risk_agg_gold", "Curated Mart", "A04", "Finance & Risk", "Elena Vance", "Liam O'Connor", "Confidential, BCBS 239", "regulatory_reporting, stress_testing", 3650, 0, 0, "EU-Central", "consumption", 1, 1, 99.9, 0, None),
            ("AST-006", "urn:aiq:edp:index:prod.rag.enterprise_policy_vector_idx", "enterprise_policy_vector_idx", "Vector Index (RAG)", "A09", "Enterprise GenAI RAG", "Priya Nair", "David Kim", "Internal, Governed Context", "internal_knowledge_rag", 365, 0, 0, "EU-Central", "consumption", 1, 1, 99.4, 1, "ROPA-003"),
            ("AST-007", "urn:aiq:edp:endpoint:prod.genai.assure_assistant_gw", "assure_assistant_gw", "GenAI Gateway Endpoint", "A09", "Enterprise GenAI RAG", "Priya Nair", "David Kim", "AI Gateway, Logged 180d+", "internal_knowledge_rag", 180, 0, 0, "EU-Central", "consumption", 1, 1, 99.7, 1, "ROPA-003"),
            ("AST-008", "urn:aiq:edp:table:prod.health.phi_claims_curated", "phi_claims_curated", "Delta Table", "A07", "Healthcare Claims", "Dr. Henrik Lind", "Ananya Rao", "PHI, Restricted", "claims_analytics", 2190, 0, 0, "US-East", "curated", 1, 1, 99.2, 0, "ROPA-004"),
            ("AST-009", "urn:aiq:edp:table:prod.marketing.legacy_campaign_leads_2021", "legacy_campaign_leads_2021", "Delta Table", "A07", "Customer 360", "Priya Nair", "Ananya Rao", "PII, Overdue Retention", "marketing_legacy", 1095, 64, 0, "EU-West", "raw", 1, 1, 91.5, 0, "ROPA-001"),
            ("AST-010", "urn:aiq:edp:table:sandbox.adhoc.unapproved_hr_export_tmp", "unapproved_hr_export_tmp", "Staging Table", "A09", "HR Analytics", "Unassigned", "Unassigned", "Special Category, Unclassified", "none", 90, 14, 0, "US-East", "raw", 0, 0, 74.0, 0, None),
        ]
        for a in assets:
            conn.execute(
                """INSERT INTO assets (id, urn, name, asset_type, platform_area, domain, owner, steward,
                   classification_tags, purpose_tags, retention_days, days_past_retention, legal_hold,
                   residency, zone, registered, abac_protected, dq_score, ai_context_approved, ropa_id, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (*a, _iso_offset(days=-120)),
            )

        # Lineage DAG (A06)
        edges = [
            ("AST-001", "AST-002", "PII Standardization + Masking View", "pipe_customer_curated_daily"),
            ("AST-002", "AST-003", "Feature Engineering + Credit Bureau Join", "pipe_credit_features_hourly"),
            ("AST-003", "AST-004", "XGBoost Training & Scoring Pipeline", "pipe_credit_risk_train"),
            ("AST-002", "AST-005", "BCBS 239 Exposure Aggregation", "pipe_bcbs_risk_agg_t1"),
            ("AST-002", "AST-006", "Anonymised Case Chunking & Embedding", "pipe_rag_vector_sync"),
            ("AST-006", "AST-007", "Entitlement-Filtered Semantic Retrieval", "svc_genai_gateway"),
        ]
        for e in edges:
            conn.execute(
                "INSERT INTO lineage_edges (source_asset_id, target_asset_id, transformation, pipeline_name) VALUES (?, ?, ?, ?)",
                e,
            )

        # ------------------------------------------------------------------
        # 5. M07 EVIDENCE REPOSITORY (TAMPER-EVIDENT SHA-256)
        # ------------------------------------------------------------------
        evidence_seed = [
            ("EVD-001", "Unity Catalog ABAC Policy Coverage Snapshot — Dec 2026", "CTL-A01-02", "OBL-002, OBL-011, OBL-014", "2026-Q4", "AST-001, AST-002, AST-008", "Catalog Snapshot", '{"sensitive_tables": 148, "abac_protected": 145, "coverage_pct": 97.97}', "Unity Catalog Connector", _iso_offset(hours=-3), _iso_offset(days=27), 365, "valid"),
            ("EVD-002", "Dynamic PII Masking Automated Gate Proof", "CTL-A03-01", "OBL-002, OBL-015", "2026-Q4", "AST-002", "Gate Decision Log", '{"policy": "POL-001", "subject": "analyst_eu", "columns_masked": ["email", "national_id"], "outcome": "MASKED"}', "Policy-as-Code Engine", _iso_offset(hours=-4), _iso_offset(days=26), 365, "valid"),
            ("EVD-003", "GenAI Gateway 180-Day WORM Log Retention Verification", "CTL-A01-04", "OBL-006, OBL-011", "2026-Q4", "AST-007", "SIEM Retention Report", '{"workspaces_verified": 12, "min_retention_days": 180, "worm_lock": true, "eu_ai_act_art26_6": "compliant"}', "SIEM Export Worker", _iso_offset(hours=-6), _iso_offset(days=84), 365, "valid"),
            ("EVD-004", "BCBS 239 Daily Risk Reconciliation Log (T+1)", "CTL-A03-03", "OBL-008", "2026-Q4", "AST-005", "Reconciliation Report", '{"source_rows": 4829104, "target_rows": 4829104, "variance_eur": 0.00, "status": "PASS"}', "Lakeflow Pipeline Runner", _iso_offset(hours=-8), _iso_offset(days=6), 1825, "valid"),
            ("EVD-005", "Access-Aware RAG Red-Team Entitlement Test Suite", "CTL-A09-01", "OBL-005, OBL-009, OBL-011", "2026-Q4", "AST-006, AST-007", "Automated Test Output", '{"test_cases": 120, "privilege_escalations": 0, "unapproved_sources_blocked": 3, "groundedness": 0.94}', "AI Security Scanner", _iso_offset(hours=-10), _iso_offset(days=20), 365, "valid"),
            ("EVD-006", "CI/CD Schema Contract Linter Run #4812", "CTL-A10-01", "OBL-001, OBL-011", "2026-Q4", "AST-002, AST-003", "CI/CD Artifact", '{"prs_scanned": 42, "breaking_changes_blocked": 2, "unjustified_pii_blocked": 1}', "GitHub Actions Webhook", _iso_offset(hours=-14), _iso_offset(days=16), 365, "valid"),
            ("EVD-007", "End-to-End Column Lineage Completeness Export", "CTL-A06-01", "OBL-005, OBL-008", "2026-Q4", "AST-001, AST-002, AST-003, AST-004, AST-005", "Lineage Graph Export", '{"critical_assets": 64, "complete_lineage": 61, "lineage_breaks": 3}', "OpenLineage Collector", _iso_offset(days=-1), _iso_offset(days=29), 365, "valid"),
            # Stale evidence items to trigger FR-029 dashboard alerts
            ("EVD-008", "High-Risk AI Credit Dataset Bias Examination Report (Q2)", "CTL-A05-01", "OBL-005, OBL-009", "2026-Q2", "AST-003", "Bias Audit Report", '{"demographic_parity_diff": 0.042, "equal_opportunity_diff": 0.031, "note": "Requires Q4 re-evaluation post Reg. 2026/1744"}', "ML Governance Team", _iso_offset(days=-105), _iso_offset(days=-15), 365, "stale"),
            ("EVD-009", "Retention Purge Job Execution Log — Legacy Campaigns", "CTL-A07-01", "OBL-004", "2026-Q3", "AST-009", "Deletion Job Log", '{"tables_scanned": 92, "tables_overdue": 2, "last_purge_status": "PARTIAL_FAIL"}', "Retention Orchestrator", _iso_offset(days=-48), _iso_offset(days=-18), 365, "stale"),
        ]
        for ev in evidence_seed:
            canonical = f"{ev[0]}|{ev[2]}|{ev[7]}|{ev[8]}|{ev[9]}"
            digest = sha256_hex(canonical)
            conn.execute(
                """INSERT INTO evidence (id, title, control_id, obligation_ids, period, asset_refs, evidence_type,
                   payload_content, sha256_hash, collector, collected_at, expires_at, retention_days, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (ev[0], ev[1], ev[2], ev[3], ev[4], ev[5], ev[6], ev[7], digest, ev[8], ev[9], ev[10], ev[11], ev[12]),
            )

        # Seed Gate Decisions (M04)
        decisions = [
            ("GD-001", "POL-001", "2.1", "Catalog / Grants", "analyst_eu@assureiq.io", "customer_profiles_curated", "ALLOW", "Dynamic masking applied to PII columns (email, national_id) for non-privileged role", None, 0, 6.4, "EVD-002", _iso_offset(hours=-1)),
            ("GD-002", "POL-004", "2.0", "AI / Context Ingestion", "rag_indexer_svc", "unapproved_hr_export_tmp", "BLOCK", "Source lacks AI context approval and contains Special Category unclassified columns", None, 0, 9.1, "EVD-005", _iso_offset(hours=-2)),
            ("GD-003", "POL-002", "1.4", "Data Sharing", "marketing_ml_team", "customer_profiles_curated", "BLOCK", "Requested purpose 'cross_sell_ai' not present in GDPR Art. 5(1)(b) purpose registry", None, 0, 5.2, "EVD-002", _iso_offset(hours=-3)),
            ("GD-004", "POL-003", "1.5", "Pipeline Orchestration", "pipe_bcbs_risk_agg_t1", "bcbs_risk_agg_gold", "ALLOW", "All critical DQ expectations passed (99.94% >= 99.0%)", None, 0, 11.8, "EVD-004", _iso_offset(hours=-5)),
            ("GD-005", "POL-005", "1.1", "CI/CD (Pipelines & Schemas)", "pr_4812_data_eng", "credit_bureau_features_gold", "BLOCK", "Breaking column removal 'debt_to_income_ratio' impacts downstream High-Risk AI model credit_risk_xgb_v4", None, 0, 14.3, "EVD-006", _iso_offset(hours=-7)),
            ("GD-006", "POL-007", "1.4", "AI / Context Ingestion", "support_agent_eu", "assure_assistant_gw", "QUARANTINE", "DLP filter quarantined prompt containing unmasked EU IBAN before LLM inference", None, 0, 7.9, "EVD-003", _iso_offset(hours=-9)),
            ("GD-007", "POL-006", "1.2", "Data Sharing", "bi_export_us", "customer_profiles_curated", "BLOCK", "Cross-border transfer EU-West -> US-East blocked under CloudLake DPA & GDPR Ch. V policy", None, 0, 4.8, "EVD-001", _iso_offset(hours=-11)),
        ]
        for gd in decisions:
            conn.execute(
                """INSERT INTO gate_decisions (id, policy_id, policy_version, enforcement_point, subject, object_asset,
                   outcome, reason, waiver_ref, is_dry_run, latency_ms, evidence_id, timestamp)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                gd,
            )

        # ------------------------------------------------------------------
        # 6. M05 CONTROL TESTS (ONGOING & SEPARATE)
        # ------------------------------------------------------------------
        tests = [
            ("TST-001", "CTL-A01-01", "ongoing", "CCM Automation Engine", _iso_offset(hours=-4), "effective", "98.6% of active tables registered with owner; 1 sandbox unregistered table flagged for triage.", "EVD-001", 214, "Unity Catalog API"),
            ("TST-002", "CTL-A01-02", "ongoing", "CCM Automation Engine", _iso_offset(hours=-2), "effective", "145/148 sensitive tables protected by ABAC row/column filters (98.0%).", "EVD-001", 148, "Unity Catalog Grants"),
            ("TST-003", "CTL-A03-01", "ongoing", "CCM Automation Engine", _iso_offset(hours=-3), "effective", "100% of sampled non-prod queries returned masked PII values.", "EVD-002", 50, "Policy-as-Code Logs"),
            ("TST-004", "CTL-A04-01", "ongoing", "CCM Automation Engine", _iso_offset(hours=-5), "deficient", "Critical null-rate expectation failed on staging batch #908 in Retail Banking ingestion pipeline.", "EVD-004", 36, "Lakeflow Event Logs"),
            ("TST-005", "CTL-A05-01", "separate", "Marcus Chen (2nd Line)", _iso_offset(days=-5), "warning", "Bias audit evidence is stale (>90 days) and requires refresh under amended EU AI Act Reg. 2026/1744.", "EVD-008", 12, "Manual Sample Review"),
            ("TST-006", "CTL-A07-01", "ongoing", "CCM Automation Engine", _iso_offset(hours=-9), "deficient", "Retention deletion job failed to purge legacy_campaign_leads_2021 (64 days past retention).", "EVD-009", 92, "Retention Orchestrator"),
            ("TST-007", "CTL-A09-01", "ongoing", "CCM Automation Engine", _iso_offset(hours=-2), "effective", "Zero privilege-escalation retrievals across 120 red-team RAG queries; 100% indexed sources allowlisted.", "EVD-005", 120, "GenAI Gateway Telemetry"),
            ("TST-008", "CTL-A08-01", "separate", "Marcus Chen (2nd Line)", _iso_offset(days=-11), "effective", "23/25 certified data products linked to approved business glossary terms and lawful basis.", "EVD-007", 25, "Periodic Control Test"),
        ]
        for t in tests:
            conn.execute(
                """INSERT INTO control_tests (id, control_id, test_type, tester, tested_at, result, summary,
                   evidence_refs, sample_size, telemetry_source)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                t,
            )

        # ------------------------------------------------------------------
        # 7. M06 NIST SP 800-55v1 MEASURES & TIME SERIES
        # ------------------------------------------------------------------
        measures = [
            ("MSR-001", "Sensitive Tables Under ABAC Policy", "Ensure all PII/PHI/Restricted tables enforce tag-driven least privilege", "All production & curated EDP schemas", "implementation", "(abac_protected_sensitive_tables / total_sensitive_tables) * 100", "%", 95.0, 100.0, "gte", "Unity Catalog ABAC policy snapshots (EVD-001)", "Daily", "Priya Nair", "IAM Telemetry Collector", "CISO & CDO", "Unity Catalog System Tables", "Executive Posture & A01 Scorecard", "A01", "CTL-A01-02", 98.0, "on_target", [91.2, 93.4, 95.1, 96.3, 97.4, 98.0]),
            ("MSR-002", "Critical Pipeline DQ Rule Pass Rate", "Prevent defective data from reaching regulatory reports & AI models", "All Tier-1 & BCBS 239 pipelines", "effectiveness", "(passed_critical_dq_runs / total_critical_dq_runs) * 100", "%", 98.0, 99.5, "gte", "Lakeflow expectation event logs (EVD-004)", "Daily", "Priya Nair", "Lakeflow Observability Collector", "CDO & Risk Committee", "Lakeflow Event Log", "A04/A05 Quality Dashboard", "A04", "CTL-A04-01", 96.4, "breach", [99.1, 99.3, 98.9, 98.5, 97.8, 96.4]),
            ("MSR-003", "Personal-Data Assets Past Retention Not Deleted", "Enforce GDPR Art. 5(1)(e) storage limitation without overdue personal data", "All EU/EEA & India personal data tables", "effectiveness", "(assets_past_retention_without_hold / total_personal_data_assets) * 100", "%", 1.0, 0.0, "lte", "Retention orchestrator deletion logs (EVD-009)", "Weekly", "Dr. Henrik Lind", "Retention Orchestrator", "DPO & Board Risk Committee", "Catalog Retention Metadata", "RPT-12 Access & Retention", "A07", "CTL-A07-01", 2.2, "breach", [0.8, 0.6, 0.9, 1.4, 1.8, 2.2]),
            ("MSR-004", "End-to-End Critical Asset Lineage Completeness", "Trace regulatory reports and AI outputs back to authoritative origins", "Tier-1 reporting & AI training assets", "implementation", "(assets_with_unbroken_lineage / total_critical_assets) * 100", "%", 92.0, 98.0, "gte", "OpenLineage graph completeness export (EVD-007)", "Weekly", "Priya Nair", "OpenLineage Collector", "Chief Architect & Internal Audit", "Unity Catalog Lineage Graph", "RPT-10 Lineage Completeness", "A06", "CTL-A06-01", 95.3, "on_target", [86.0, 88.5, 90.4, 92.1, 94.0, 95.3]),
            ("MSR-005", "Mean Time to Revoke Leaver EDP Access", "Minimise window of residual access after HR termination event", "All EDP workspaces and catalogs", "efficiency", "AVG(revoke_timestamp - hr_termination_timestamp) in hours", "hrs", 8.0, 4.0, "lte", "IdP SCIM deprovisioning logs", "Weekly", "Priya Nair", "Okta/Entra SCIM Connector", "CISO & Internal Audit", "Identity Provider Audit Stream", "RPT-04 Measures Scorecard", "A01", "CTL-A01-02", 3.4, "on_target", [9.2, 7.8, 6.1, 5.0, 4.2, 3.4]),
            ("MSR-006", "Access-Aware RAG Unauthorized Retrieval Leaks", "Guarantee zero privilege escalation through enterprise GenAI retrieval", "All production RAG indexes & GenAI endpoints", "effectiveness", "COUNT(red_team_retrievals_returning_unauthorized_chunks)", "leaks", 0.0, 0.0, "lte", "Automated AI security test logs (EVD-005)", "Daily", "Priya Nair", "AI Security Test Harness", "Head of AI Compliance & CISO", "GenAI Gateway Audit Logs", "RPT-13 Context Layer Compliance", "A09", "CTL-A09-01", 0.0, "on_target", [2.0, 1.0, 0.0, 0.0, 0.0, 0.0]),
            ("MSR-007", "AI Deployer Workspaces Meeting 6-Month Log Retention", "Satisfy EU AI Act Art. 26(6) legal minimum 6-month automatic logging", "All AI/GenAI production workspaces", "implementation", "(workspaces_with_180d_worm_logs / total_ai_workspaces) * 100", "%", 100.0, 100.0, "gte", "SIEM retention compliance report (EVD-003)", "Daily", "Marcus Chen", "SIEM Export Worker", "Legal & Internal Audit", "SIEM Configuration API", "RPT-01 Board Summary", "A01", "CTL-A01-04", 100.0, "on_target", [91.7, 91.7, 100.0, 100.0, 100.0, 100.0]),
            ("MSR-008", "Notifiable Personal Data Breaches Reported Within 72h", "Meet GDPR Art. 33 statutory 72-hour supervisory notification deadline", "All confirmed personal-data breaches", "impact", "(breaches_notified_within_72h / total_notifiable_breaches) * 100", "%", 100.0, 100.0, "gte", "Incident register notification timestamps", "Real-time", "Dr. Henrik Lind", "Incident Clock Service", "Board & DPO", "M11 Incident Clock Store", "RPT-08 Breach Clocks", "A04", "CTL-A07-01", 100.0, "on_target", [100.0, 100.0, 100.0, 100.0, 100.0, 100.0]),
            ("MSR-009", "Training Datasets With Current Bias Examination", "Ensure EU AI Act Art. 10 representativeness & bias verification", "High-risk AI training/validation datasets", "implementation", "(datasets_with_valid_bias_audit / total_high_risk_datasets) * 100", "%", 90.0, 100.0, "gte", "Dataset approval & bias audit records (EVD-008)", "Monthly", "Priya Nair", "ML Governance Collector", "AI Risk Committee", "MLflow Registry & Catalog", "A05 Data Quality Dashboard", "A05", "CTL-A05-01", 83.3, "warning", [75.0, 75.0, 83.3, 91.7, 91.7, 83.3]),
            ("MSR-010", "Breaking Schema Changes Reaching Consumers", "Measure impact of CI/CD schema contract enforcement", "All certified domain data contracts", "impact", "COUNT(unplanned_breaking_schema_incidents_30d)", "incidents", 1.0, 0.0, "lte", "CI/CD contract linter & incident logs (EVD-006)", "Monthly", "Priya Nair", "CI/CD Webhook Collector", "CDO & Domain Owners", "GitHub Actions & ITSM", "A10 Data Modeling Dashboard", "A10", "CTL-A10-01", 0.0, "on_target", [3.0, 2.0, 1.0, 1.0, 0.0, 0.0]),
        ]
        periods = ["2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12"]
        for m in measures:
            hist = m[21]
            snap_payload = json.dumps({"measure_id": m[0], "period": "2026-12", "value": m[19], "source": m[15]}, sort_keys=True)
            snap_hash = sha256_hex(snap_payload)
            conn.execute(
                """INSERT INTO measures (id, name, goal, scope, measure_type, formula, unit, interim_target,
                   final_target, target_direction, implementation_evidence, frequency, owner, collector,
                   customer, data_source, reporting_format, platform_area, control_id, current_value,
                   status, last_computed_at, snapshot_hash)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (*m[:21], _iso_offset(hours=-2), snap_hash),
            )
            for idx, val in enumerate(hist):
                st = "on_target"
                if m[9] == "gte":
                    st = "on_target" if val >= m[7] else ("warning" if val >= m[7] - 5 else "breach")
                else:
                    st = "on_target" if val <= m[7] else ("warning" if val <= m[7] + 1 else "breach")
                conn.execute(
                    """INSERT INTO measure_values (measure_id, period, value, target, status, computed_at, data_source_snapshot)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (m[0], periods[idx], val, m[8], st, _iso_offset(days=-(5 - idx) * 30), json.dumps({"period": periods[idx], "value": val, "source": m[15]})),
                )

        # ------------------------------------------------------------------
        # 8. M08 EXCEPTIONS & WAIVERS
        # ------------------------------------------------------------------
        exceptions = [
            ("EXC-001", "CTL-A03-02", "POL-002", "customer_profiles_curated — temporary purpose 'churn_pilot_q4'", "Controlled 30-day executive churn prediction sandbox using pseudonymised customer cohorts.", "Row-level anonymisation + isolated VPC workspace + 2nd-line weekly query audit", "medium", "Priya Nair", "compliance", "Marcus Chen", _date_offset(14), "approved"),
            ("EXC-002", "CTL-A02-01", "POL-006", "bcbs_risk_agg_gold — emergency DR failover replica in UK-South", "Temporary cross-region failover testing during EU-Central network maintenance window.", "Customer-managed BYOK encryption + auto-wipe script post-DR test", "high", "Priya Nair", "executive", None, _date_offset(25), "pending"),
            ("EXC-003", "CTL-A04-01", "POL-003", "retail_banking_raw — relax non-critical format expectation during core migration", "Legacy COBOL feed produces trailing whitespace in postal code until patch v4.2.", "Downstream trim transform + daily manual reconciliation by steward", "low", "Priya Nair", "compliance", "Marcus Chen", _date_offset(4), "approved"),
            ("EXC-004", "CTL-A09-01", "POL-004", "legacy_wiki_docs — temporary RAG indexing prior to metadata backfill", "Waiver expired automatically after 14 days; policy POL-004 re-applied block.", "Manual document review before indexing", "medium", "Priya Nair", "compliance", "Marcus Chen", _date_offset(-5), "expired"),
        ]
        for ex in exceptions:
            conn.execute(
                """INSERT INTO exceptions (id, control_id, policy_id, scope, justification, compensating_controls,
                   residual_risk, requested_by, required_approver_role, approver, expiry_date, status, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (*ex, _iso_offset(days=-18), now),
            )

        # ------------------------------------------------------------------
        # 9. M09 ISSUES & REMEDIATION
        # ------------------------------------------------------------------
        issues = [
            ("ISS-001", "Critical DQ Gate Failure in Retail Banking Ingestion Pipeline", "CCM Control Test (TST-004)", "CTL-A04-01", "A04", "critical", "Priya Nair", _date_offset(3), "Fix upstream null-key schema regression in CDC connector and re-run Lakeflow expectation suite.", None, 0, None, 0, "in_progress"),
            ("ISS-002", "Legacy Campaign Table 64 Days Past GDPR Retention Limit", "CCM Control Test (TST-006)", "CTL-A07-01", "A07", "high", "Dr. Henrik Lind", _date_offset(-2), "Execute automated purge job on legacy_campaign_leads_2021 or record formal legal hold with DPO evidence.", None, 0, None, 1, "open"),
            ("ISS-003", "Refresh Credit AI Dataset Bias Examination Under Reg. 2026/1744", "Separate Evaluation (TST-005)", "CTL-A05-01", "A05", "high", "Priya Nair", _date_offset(10), "Re-run demographic parity & subgroup representativeness audit and attach updated datasheet evidence.", "EVD-008", 0, None, 0, "pending_retest"),
            ("ISS-004", "Unregistered Staging Table Discovered in HR Sandbox", "Discovery Scan (A01)", "CTL-A01-01", "A01", "high", "Priya Nair", _date_offset(5), "Quarantine unapproved_hr_export_tmp, assign accountable owner, or purge unauthorized special-category export.", None, 0, None, 0, "open"),
            ("ISS-005", "Remediate 3 Lineage Breaks in Legacy Reporting Views", "Lineage Monitor (A06)", "CTL-A06-01", "A06", "medium", "Priya Nair", _date_offset(-10), "Instrument OpenLineage Spark listener on 3 legacy SQL jobs; verified 100% lineage restoration.", "EVD-007", 1, "Marcus Chen", 0, "closed"),
        ]
        for iss in issues:
            conn.execute(
                """INSERT INTO issues (id, title, source, control_id, platform_area, severity, owner, due_date,
                   action_plan, retest_evidence_id, retest_passed, retested_by, escalated, status, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (*iss, _iso_offset(days=-12), now),
            )

        # ------------------------------------------------------------------
        # 10. M10 RISKS & KRIs
        # ------------------------------------------------------------------
        risks = [
            ("RSK-001", "Unlawful Retention of Personal Data Beyond Statutory Limits", "Privacy & Regulatory", "A07", "Dr. Henrik Lind", 20, 14, 10, "CTL-A07-01, CTL-A01-01", "% Personal-data assets past retention", 2.2, "%", 0.5, 1.5, "red", "Escalate to DPO & CDO; trigger emergency retention purge or documented legal hold within 48h."),
            ("RSK-002", "Degraded Data Quality Propagating into BCBS 239 & AI Models", "Data Integrity", "A04", "Priya Nair", 20, 12, 10, "CTL-A04-01, CTL-A03-03", "Critical pipeline DQ pass rate", 96.4, "%", 99.0, 97.5, "red", "Halt downstream publishing via Lakeflow fail gate; convene P1 data engineering incident bridge."),
            ("RSK-003", "High-Risk AI Training Data Non-Compliance (EU AI Act Art. 10)", "AI Governance", "A05", "Marcus Chen", 25, 11, 12, "CTL-A05-01, CTL-A06-01", "% High-risk datasets with current bias audit", 83.3, "%", 95.0, 85.0, "yellow", "Freeze model retraining promotion gate until updated bias examination evidence is verified."),
            ("RSK-004", "Unauthorized Sensitive Disclosure via Enterprise GenAI RAG", "AI Security / Context Layer", "A09", "Priya Nair", 25, 6, 8, "CTL-A09-01, CTL-A09-02", "Unauthorized RAG retrieval leaks (30d)", 0.0, "leaks", 0.0, 1.0, "green", "Auto-revoke GenAI gateway index token and trigger SIEM P1 alert on any leak > 0."),
            ("RSK-005", "Cross-Border Data Residency Breach (CloudLake DPA / GDPR Ch. V)", "Contractual & Residency", "A02", "Marcus Chen", 16, 5, 8, "CTL-A02-01, CTL-A01-02", "Unapproved cross-region transfers blocked/missed", 0.0, "missed", 0.0, 0.0, "green", "Enforce default-deny sharing gate POL-006 and alert Legal within 1 hour."),
        ]
        for r in risks:
            conn.execute(
                """INSERT INTO risks_kris (id, title, category, platform_area, owner, inherent_score, residual_score,
                   appetite_threshold, linked_controls, kri_name, kri_current, kri_unit, kri_green_max,
                   kri_yellow_max, kri_status, preplanned_action, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (*r, now),
            )

        # ------------------------------------------------------------------
        # 11. M11 INCIDENTS & LIVE 72-HOUR GDPR BREACH CLOCK
        # ------------------------------------------------------------------
        # Awareness 18.5 hours ago -> ~53.5 hours remaining on the live 72-hour GDPR Art. 33 countdown!
        breach_awareness = _iso_offset(hours=-18.5)
        breach_deadline = _iso_offset(hours=53.5)
        incidents = [
            ("INC-001", "Misconfigured Export Job Exposed EU Customer Cohort to Staging Bucket", "Personal Data Breach", "critical", 1, breach_awareness, breach_deadline, None, None, "AST-002", 4120, "Dr. Henrik Lind", "contained", "Temporary misconfiguration in staging sync copied 4,120 masked/partially pseudonymised EU customer rows into an internal non-prod bucket for 47 minutes. Access revoked; DPO preparing GDPR Art. 33 supervisory notice."),
            ("INC-002", "DLP Gateway Blocked Unmasked IBAN in GenAI Support Prompt", "Data Leakage Prevention", "medium", 0, _iso_offset(hours=-9), None, None, None, "AST-007", 1, "Priya Nair", "closed", "POL-007 automatically quarantined prompt before reaching external LLM endpoint. Zero external data exfiltration."),
            ("INC-003", "Historical: Q3 Partner SFTP Credential Exposure (Notified in 31h)", "Personal Data Breach", "high", 1, _iso_offset(days=-45), _iso_offset(days=-42), _iso_offset(days=-43.7), _iso_offset(days=-43.2), "AST-001", 890, "Dr. Henrik Lind", "closed", "Partner SFTP key rotated within 2 hours; supervisory authority notified at 31 hours (within 72h GDPR Art. 33 mandate)."),
        ]
        for inc in incidents:
            conn.execute(
                """INSERT INTO incidents (id, title, incident_type, severity, personal_data_breach, awareness_time,
                   authority_deadline, authority_notified_at, individuals_notified_at, affected_assets,
                   affected_records_est, owner, status, summary)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                inc,
            )

        # ------------------------------------------------------------------
        # 12. M13 SEPARATE 3RD-LINE AUDITOR FINDINGS
        # ------------------------------------------------------------------
        auditor_findings = [
            ("AUD-F-001", "FY26 Q4 Independent EDP Compliance Assurance", "CTL-A07-01", "Retention Enforcement Exception Handling Lacks Automated Legal-Hold Sync", "needs_improvement", "WP-2026-A07-04", "Independent re-performance of retention purge jobs identified 2 legacy tables exceeding storage limitation by >30 days without an automated legal-hold flag from Legal.", "Sarah Al-Mansoor (Internal Audit)", _iso_offset(days=-4)),
            ("AUD-F-002", "FY26 Q4 Independent EDP Compliance Assurance", "CTL-A09-01", "GenAI Context Layer Entitlement Isolation Verified Effective", "satisfactory", "WP-2026-A09-01", "Independent red-team sampling of 40 cross-department prompts confirmed Unity Catalog ABAC filters accurately restrict RAG retrieval chunks.", "Sarah Al-Mansoor (Internal Audit)", _iso_offset(days=-2)),
            ("AUD-F-003", "FY26 Q4 Independent EDP Compliance Assurance", "CTL-A05-01", "AI Dataset Bias Evidence Not Refreshed After Reg. (EU) 2026/1744 Amendment", "needs_improvement", "WP-2026-A05-02", "Second-line control review cycle lagged regulatory amendment flagging; recommend tying bias datasheet expiry directly to training pipeline gates.", "Sarah Al-Mansoor (Internal Audit)", _iso_offset(days=-1)),
        ]
        for af in auditor_findings:
            conn.execute(
                """INSERT INTO auditor_findings (id, engagement, control_id, title, rating, workpaper_ref,
                   finding_detail, auditor, recorded_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                af,
            )

        # ------------------------------------------------------------------
        # 13. M14 MATURITY ASSESSMENTS (CSF 2.0 TIERS 1-4 ACROSS A01-A10)
        # ------------------------------------------------------------------
        maturity = [
            ("MAT-A01", "A01", "Data Platform Management", 4, 4, "Marcus Chen", _date_offset(-15), "Target Tier 4 (Adaptive) achieved across ABAC, encryption, and 6-month immutable logging.", None),
            ("MAT-A02", "A02", "Data Architecture", 3, 4, "Marcus Chen", _date_offset(-15), "Automate architecture review policy checks inside Terraform IaC pipelines.", None),
            ("MAT-A03", "A03", "Data Transformations", 3, 4, "Marcus Chen", _date_offset(-15), "Expand automated purpose-limitation policy coverage to all legacy Spark batch jobs.", None),
            ("MAT-A04", "A04", "Data Pipelines & Monitoring", 3, 4, "Marcus Chen", _date_offset(-15), "Remediate critical DQ gate flakiness on Retail Banking CDC feeds and automate stress runbook drills.", "ISS-001"),
            ("MAT-A05", "A05", "Data Quality", 2, 4, "Marcus Chen", _date_offset(-15), "Automate continuous AI representativeness/bias profiling prior to model training.", "ISS-003"),
            ("MAT-A06", "A06", "Lineage", 3, 4, "Marcus Chen", _date_offset(-15), "Eliminate remaining manual external-dataset provenance intake forms via API connectors.", None),
            ("MAT-A07", "A07", "Metadata Management", 2, 4, "Dr. Henrik Lind", _date_offset(-15), "Automate legal-hold integration with retention deletion jobs and achieve 100% RoPA linkage.", "ISS-002"),
            ("MAT-A08", "A08", "Business Context", 3, 3, "Elena Vance", _date_offset(-15), "Maintain >=95% certified product glossary linkage and EU AI Act Art. 10 assumptions.", None),
            ("MAT-A09", "A09", "Context Layer (AI / GenAI)", 4, 4, "Marcus Chen", _date_offset(-15), "Access-aware RAG, source allowlisting, and DLP gateway operating at Tier 4 Adaptive.", None),
            ("MAT-A10", "A10", "Data Modeling", 3, 4, "Priya Nair", _date_offset(-15), "Extend sensitive-attribute schema linter to cover NoSQL/JSON event payloads.", None),
        ]
        for mt in maturity:
            conn.execute(
                """INSERT INTO maturity_assessments (id, area_code, area_name, current_tier, target_tier, assessor,
                   assessed_at, gaps, gap_issue_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                mt,
            )

        # ------------------------------------------------------------------
        # 14. A01-A10 ALL 45 EDP AREA ELEMENTS (FROM REQUIREMENTS FR-049..FR-183)
        # ------------------------------------------------------------------
        elements = [
            # A01 (6)
            ("ELM-A01-1", "A01", "Data Platform Management", "Platform asset inventory", "Every data & AI asset registered with owner and classification before use", "Catalog registration gate & discovery scans", "% assets registered with owner (98.6%); # unregistered found (1)", "Catalog extracts; scan results", "AI RMF GOVERN 1.6; ISO 38505-1", "compliant", 98.6),
            ("ELM-A01-2", "A01", "Data Platform Management", "Identity and access governance", "Least privilege, attribute-based access by classification, periodic review", "Catalog grants, ABAC policies, row/column filters", "% sensitive tables under ABAC (98.0%); leaver revoke 3.4h", "Grant snapshots; review records", "GDPR Art. 25, 32; COSO P11", "compliant", 98.0),
            ("ELM-A01-3", "A01", "Data Platform Management", "Encryption, key & secret management", "Data encrypted at rest/in transit; secrets in vault", "Platform config policies; secret scanning in CI/CD", "100% encrypted stores; 0 secrets in code", "Config scans", "GDPR Art. 32(1)(a)", "compliant", 100.0),
            ("ELM-A01-4", "A01", "Data Platform Management", "Environment segregation & change control", "Separate dev/test/prod; approved changes only", "Workspace bindings; CI/CD approvals", "100% prod changes via pipeline; 0 direct prod changes", "Change records; deployment logs", "COSO ICIF; AI RMF GOVERN 2.1", "compliant", 100.0),
            ("ELM-A01-5", "A01", "Data Platform Management", "Audit logging & retention", "All access and changes logged; retained >= 6 months for AI deployers", "Audit log system tables exported to SIEM; WORM retention", "100% workspaces with >=180d immutable logs", "Log config; retention reports", "EU AI Act Art. 12, 26(6)", "compliant", 100.0),
            ("ELM-A01-6", "A01", "Data Platform Management", "Resilience & availability", "Backup, restore testing, availability monitoring", "Backup policies; quarterly restore tests", "100% restore tests successful; RTO 1.8h", "Restore test reports", "GDPR Art. 32(1)(b)-(d)", "compliant", 99.5),
            # A02 (4)
            ("ELM-A02-1", "A02", "Data Architecture", "Architecture standards & reference patterns", "Approved zones (raw/curated/consumption), storage & sharing patterns", "Architecture review gate before new domains/products", "96% new data products passing architecture review", "Review records", "BCBS 239 P2; ISO 38505-1", "compliant", 96.0),
            ("ELM-A02-2", "A02", "Data Architecture", "Privacy & protection by design", "Minimisation and protection designed in; default-deny sharing", "Design checklist in architecture review; default-deny", "94% designs with privacy review; 0 post-release defects", "Design reviews; DPIA links", "GDPR Art. 25, 35", "compliant", 94.0),
            ("ELM-A02-3", "A02", "Data Architecture", "Data residency & transfer controls", "Personal data stays in permitted locations (EU/IN/US)", "Region policies (POL-006); sharing restrictions", "100% personal-data assets in permitted regions", "Location reports", "GDPR Ch. V; DPDP Act 2023", "compliant", 100.0),
            ("ELM-A02-4", "A02", "Data Architecture", "Data domain ownership", "Each domain/product has accountable owner and steward", "Mandatory owner metadata in catalog", "100% domains with accountable owner & steward", "Catalog metadata", "ISO 38505-1; AI RMF GOVERN 2.1", "compliant", 100.0),
            # A03 (4)
            ("ELM-A03-1", "A03", "Data Transformations", "Transformation logic under version control", "All transformation code versioned, peer-reviewed, tested", "CI/CD for pipelines; branch protection", "99.2% pipelines deployed from VCS; 1 escaped defect", "Repo history; PR reviews", "EU AI Act Art. 10(2)(c); COSO P13", "compliant", 99.2),
            ("ELM-A03-2", "A03", "Data Transformations", "Purpose limitation & minimisation in transforms", "Only needed attributes flow downstream; purpose tags respected", "Column-level policy checks (POL-002); purpose tags", "2 pipelines flagged for purpose mismatch (blocked)", "Policy check results", "GDPR Art. 5(1)(b)-(c)", "attention", 91.0),
            ("ELM-A03-3", "A03", "Data Transformations", "Pseudonymisation & masking transforms", "Sensitive fields transformed per classification tag", "Masking functions & ABAC policies (POL-001)", "100% sensitive columns masked in non-prod/consumption", "Tag-policy reports", "GDPR Art. 32(1)(a)", "compliant", 100.0),
            ("ELM-A03-4", "A03", "Data Transformations", "Reconciliation & integrity checks", "Totals and counts reconcile source to target within tolerance", "Automated reconciliation steps in pipelines", "99.94% runs reconciled within tolerance", "Reconciliation logs", "BCBS 239 P3", "compliant", 99.9),
            # A04 (5)
            ("ELM-A04-1", "A04", "Data Pipelines & Monitoring", "Pipeline registration & SLA definition", "Each pipeline has owner, schedule, SLA, criticality", "Orchestrator metadata required at deploy", "98% pipelines with owner and SLA", "Orchestrator config", "BCBS 239 P5; AI RMF GOVERN 1.5", "compliant", 98.0),
            ("ELM-A04-2", "A04", "Data Pipelines & Monitoring", "Quality gates in pipelines", "Records violating rules warned, dropped, or fail run per severity", "Lakeflow expectations (POL-003) at each layer", "96.4% rule pass rate (1 critical failure open: ISS-001)", "Event log metrics", "EU AI Act Art. 10(3)", "non_compliant", 84.0),
            ("ELM-A04-3", "A04", "Data Pipelines & Monitoring", "Operational monitoring & alerting", "Failures, delays, volume anomalies, drift routed to owners", "Observability stack; alert routing to ITSM", "97.5% alerts triaged within SLA; MTTR 1.4h", "Alert logs; tickets", "AI RMF MEASURE 2.4; COSO", "compliant", 97.5),
            ("ELM-A04-4", "A04", "Data Pipelines & Monitoring", "Incident & breach handling for data", "Data incidents classified; personal-data breaches notified <=72h", "Incident workflow with live 72h clock (M11)", "100% on-time notifications; 1 active breach clock (53.5h left)", "Incident records", "GDPR Art. 33; DPDP Rules", "attention", 95.0),
            ("ELM-A04-5", "A04", "Data Pipelines & Monitoring", "Adaptability for ad hoc & stress requests", "Pipelines produce required risk data on demand during stress", "Tested stress runbooks", "92% ad hoc stress requests delivered in target time", "Runbook test logs", "BCBS 239 P6", "compliant", 92.0),
            # A05 (4)
            ("ELM-A05-1", "A05", "Data Quality", "Data quality dimensions & rules catalog", "Rules for accuracy, completeness, timeliness, validity per CDE", "Rules stored in catalog; executed in pipelines & monitors", "94.5% critical data elements with active rules", "Rule catalog; results", "GDPR Art. 5(1)(d); BCBS 239 P3-5", "compliant", 94.5),
            ("ELM-A05-2", "A05", "Data Quality", "Representativeness & bias checks for AI datasets", "Training/validation/test data checked for representativeness & bias", "Dataset approval gate before AI training", "83.3% training datasets with current bias audit (ISS-003)", "Dataset approval records", "EU AI Act Art. 10(2)(f)-(h); MEASURE 2.11", "attention", 83.3),
            ("ELM-A05-3", "A05", "Data Quality", "Data quality monitoring & profiling", "Continuous table profiling with anomaly alerts", "Unity Catalog DQ monitors on curated tables", "MTTD DQ incident: 18 minutes", "Monitor results", "COSO P13", "compliant", 96.8),
            ("ELM-A05-4", "A05", "Data Quality", "Issue management & correction", "DQ issues logged, owned, fixed; personal data rectified promptly", "DQ issue workflow (M09)", "Median 2.4 days to resolve; 0 repeat critical issues", "Issue log", "GDPR Art. 5(1)(d)", "compliant", 95.0),
            # A06 (4)
            ("ELM-A06-1", "A06", "Lineage", "Automated end-to-end lineage capture", "Lineage captured source -> transforms -> reports, features & models", "OpenLineage / Unity Catalog lineage enabled on all compute", "95.3% critical assets with unbroken lineage", "Lineage graphs", "EU AI Act Art. 10(2)(b), 17(1)(f)", "compliant", 95.3),
            ("ELM-A06-2", "A06", "Lineage", "Provenance for third-party & training data", "Origin, licence and original purpose recorded at intake", "Dataset intake form linked to catalog", "96% external/training datasets with provenance record", "Intake records", "EU AI Act Art. 10(2)(b); Playbook GOVERN 4.2", "compliant", 96.0),
            ("ELM-A06-3", "A06", "Lineage", "Impact analysis for change", "Lineage queried to assess downstream impact before changes", "CI/CD change gate queries lineage API", "98% schema changes with lineage impact report", "Change records", "COSO P9; ERM P15", "compliant", 98.0),
            ("ELM-A06-4", "A06", "Lineage", "Lineage for regulatory reporting & audit", "Trace reported figures and AI outputs back to authoritative sources", "Lineage export package for auditors", "100% audit trace requests answered from lineage", "Audit request logs", "BCBS 239 P3, P7; EU AI Act Art. 12", "compliant", 100.0),
            # A07 (4)
            ("ELM-A07-1", "A07", "Metadata Management", "Technical, business & operational metadata", "Schemas, owners, classifications, quality scores, usage captured", "Catalog as system of record; mandatory fields", "96.2% assets with mandatory metadata complete", "Catalog completeness report", "AI RMF GOVERN 1.6; EU AI Act Art. 11", "compliant", 96.2),
            ("ELM-A07-2", "A07", "Metadata Management", "Classification & tagging", "PII, Special Category, PCI, PHI tags applied automatically & reviewed", "Auto-classification scans; tag-driven policies", "98.8% columns scanned; 0.4% sample false-negative rate", "Classification results", "GDPR Art. 9, 32", "compliant", 98.8),
            ("ELM-A07-3", "A07", "Metadata Management", "Records of processing (RoPA) linkage", "Personal-data datasets linked to processing activities & purposes", "RoPA entries referenced in catalog", "93.5% personal-data assets linked to RoPA", "RoPA; catalog", "GDPR Art. 30", "attention", 93.5),
            ("ELM-A07-4", "A07", "Metadata Management", "Retention metadata & enforcement", "Retention period per asset; automated deletion executed", "Retention jobs driven by catalog metadata", "2.2% personal-data assets past retention (ISS-002)", "Deletion logs", "GDPR Art. 5(1)(e); EU AI Act Art. 17(1)(f)", "non_compliant", 79.0),
            # A08 (4)
            ("ELM-A08-1", "A08", "Business Context", "Business glossary & critical data elements", "Agreed business definitions linked to certified technical assets", "Glossary terms required on certified products", "92.0% certified products linked to glossary terms", "Glossary links", "AI RMF MAP 1.1, 1.3; COSO ERM P6", "compliant", 92.0),
            ("ELM-A08-2", "A08", "Business Context", "Purpose & legal basis registry", "Each personal-data use has documented purpose & lawful basis", "Purpose tags checked at access/request time (POL-002)", "14 unauthorized purpose requests blocked in 30d", "Purpose registry; access logs", "GDPR Art. 5(1)(a)-(b); DPDP Rules", "compliant", 96.5),
            ("ELM-A08-3", "A08", "Business Context", "Use-case & business value record", "Document why data/AI product exists, intended users, value, risk tier", "Intake record required before provisioning", "97% products with approved intake record", "Intake records", "AI RMF MAP 1.4, MAP 3.3", "compliant", 97.0),
            ("ELM-A08-4", "A08", "Business Context", "Assumptions about what data represents", "Documented assumptions and known limits of data per AI use", "Dataset documentation template (Datasheet)", "91% AI datasets with documented assumptions", "Datasheets", "EU AI Act Art. 10(2)(d), 10(4)", "compliant", 91.0),
            # A09 (6 — incl. definition note context + 5 active technical controls)
            ("ELM-A09-1", "A09", "Context Layer (AI / GenAI)", "Context layer scope & governance boundary", "Semantic/RAG context layer feeding AI/agents anchored to official AI & GenAI controls", "Context governance registry & gateway boundary", "100% enterprise RAG & agent context pipelines in scope", "Architecture scope register", "AI RMF MAP 4.1; COSO GenAI 2026", "compliant", 100.0),
            ("ELM-A09-2", "A09", "Context Layer (AI / GenAI)", "Governed context sources", "Only approved, classified, owned sources can feed retrieval/semantic layers", "Allowlist in context/retrieval service (POL-004)", "100% indexed sources approved; 3 unapproved blocked", "Index manifests", "AI RMF MAP 4.1; COSO GenAI", "compliant", 100.0),
            ("ELM-A09-3", "A09", "Context Layer (AI / GenAI)", "Access-aware retrieval", "Retrieval respects user entitlements (zero privilege escalation via AI)", "Query-time entitlement check; ABAC on vector indexes", "0 unauthorized retrievals in 120 red-team tests", "Test results; access logs", "GDPR Art. 32; OWASP LLM02/08/09:2026", "compliant", 100.0),
            ("ELM-A09-4", "A09", "Context Layer (AI / GenAI)", "Prompt, context & output logging", "Log prompts, retrieved context & outputs with masking & >=6m retention", "GenAI Gateway logging with PII masking", "100% GenAI apps logged; 99.6% interactions traceable", "Gateway logs", "COSO GenAI; EU AI Act Art. 12", "compliant", 99.6),
            ("ELM-A09-5", "A09", "Context Layer (AI / GenAI)", "Grounding & freshness", "Context indexes stay current and outputs grounded in approved sources", "Index freshness SLAs; groundedness evals", "0.94 groundedness score; 0% stale index sources", "Evaluation results", "AI RMF MAP 2.2, MEASURE 2.5; OWASP LLM07", "compliant", 96.0),
            ("ELM-A09-6", "A09", "Context Layer (AI / GenAI)", "Data leakage controls (Prompt/Output DLP)", "Prevent confidential data leaving via prompts or generated outputs", "DLP & output filters at GenAI gateway (POL-007)", "11 leakage events blocked; 0 missed in testing", "DLP logs", "COSO GenAI; OWASP LLM02:2026", "compliant", 99.0),
            # A10 (4)
            ("ELM-A10-1", "A10", "Data Modeling", "Modeling standards & review", "Conceptual, logical, physical models follow standards and are reviewed", "Model review gate in CI/CD for schema changes", "97.5% schema changes peer-reviewed", "Review records", "EU AI Act Art. 10(2)(a); BCBS 239 P2", "compliant", 97.5),
            ("ELM-A10-2", "A10", "Data Modeling", "Minimisation & sensitive-attribute design", "Models avoid unnecessary personal/special-category columns; isolate sensitive fields", "Schema linter for sensitive columns (POL-005)", "0 unjustified personal attributes promoted to prod", "Linter results", "GDPR Art. 5(1)(c), Art. 25", "compliant", 98.5),
            ("ELM-A10-3", "A10", "Data Modeling", "Schema contracts & change management", "Producer-consumer contracts; breaking changes blocked", "Contract checks in CI/CD pipeline (POL-005)", "0 breaking schema changes reaching consumers", "Contract test results", "COSO P9; AI RMF GOVERN 1.4", "compliant", 100.0),
            ("ELM-A10-4", "A10", "Data Modeling", "Model documentation linked to glossary & lineage", "Entities and attributes documented and linked in catalog", "Catalog integration", "94.0% entities documented & linked", "Catalog metadata", "EU AI Act Art. 11; AI RMF MEASURE 2.1", "compliant", 94.0),
        ]
        for el in elements:
            conn.execute(
                """INSERT INTO edp_area_elements (id, area_code, area_name, element_name, enforce_summary, enforced_at,
                   measure_summary, evidence_summary, anchor, status, score)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                el,
            )

        # ------------------------------------------------------------------
        # 15. INT-01..INT-14 ENTERPRISE INTEGRATIONS
        # ------------------------------------------------------------------
        integrations = [
            ("INT-01", "Unity Catalog (Databricks Lakehouse)", "Read assets, tags, grants, lineage; push ABAC policies; ingest audit log tables", "Bi-directional REST API", "connected", _iso_offset(hours=-0.1), 14820),
            ("INT-02", "Lakeflow Pipeline Orchestration & DQ", "Read expectation results & event logs; inject inline fail/warn gates", "API / Event Log Stream", "connected", _iso_offset(hours=-0.2), 6420),
            ("INT-03", "GitHub Enterprise CI/CD", "Execute schema contract linter & secret scans; block merges on violation", "Pipeline Task / Webhook", "connected", _iso_offset(hours=-0.5), 312),
            ("INT-04", "Okta / Microsoft Entra ID", "Users, groups, roles for RBAC/ABAC, SCIM leaver revocation & SoD", "SCIM 2.0 / OIDC", "connected", _iso_offset(hours=-0.3), 890),
            ("INT-05", "Microsoft Sentinel / Splunk SIEM", "Stream gate decisions & violations; ingest security & breach incidents", "Kafka Event Stream", "connected", _iso_offset(hours=-0.1), 22410),
            ("INT-06", "ServiceNow ITSM", "Bi-directional ticketing for compliance issues, P1 incidents & break-glass", "REST API", "connected", _iso_offset(hours=-0.4), 145),
            ("INT-07", "OneTrust Privacy Hub", "Synchronise GDPR Art. 30 RoPA, Art. 35 DPIAs & consent purpose tags", "REST API", "connected", _iso_offset(hours=-1.2), 210),
            ("INT-08", "Enterprise GRC / ERM Platform", "Publish residual compliance risks, KRIs & control health roll-up", "REST API", "connected", _iso_offset(hours=-2.0), 68),
            ("INT-09", "Icertis Contract Management", "Sync DPA, BAA, DSA & SLA contractual clauses and expiry alerts", "REST API", "connected", _iso_offset(hours=-6.0), 19),
            ("INT-10", "Workday HRIS & LMS", "Joiner/leaver access revocation triggers & compliance training status", "REST API", "connected", _iso_offset(hours=-1.5), 114),
            ("INT-11", "Enterprise GenAI Gateway & MLflow", "Model/dataset registry links; prompt/context/output logs & DLP alerts", "API / Log Stream", "connected", _iso_offset(hours=-0.1), 9840),
            ("INT-12", "Datadog / OpenTelemetry Observability", "Pipeline freshness, SLA latency, volume anomaly & drift alerts", "Metrics API", "connected", _iso_offset(hours=-0.2), 4510),
            ("INT-13", "AWS S3 Object Lock (WORM Evidence Store)", "Immutable SHA-256 hashed evidence retention with legal hold support", "S3 Object Lock API", "connected", _iso_offset(hours=-0.3), 524),
            ("INT-14", "Power BI / Executive Lakehouse Share", "Publish governed compliance posture datasets for Board analytics", "Delta Sharing / API", "connected", _iso_offset(hours=-1.0), 38),
        ]
        for i in integrations:
            conn.execute(
                """INSERT INTO integrations (id, system_name, purpose, interface_type, status, last_sync_at, events_24h)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                i,
            )

        # ------------------------------------------------------------------
        # 16. ARCHIVED BOARD REPORTS (M12)
        # ------------------------------------------------------------------
        conn.execute(
            """INSERT INTO board_reports (id, report_code, title, audience, generated_by, generated_at, posture_score, summary_json)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                "BRPT-2026-11", "RPT-01", "Board Compliance & Risk Summary — November 2026",
                "Board Audit & Risk Committee", "Marcus Chen", _iso_offset(days=-21), 91.4,
                json.dumps({"obligations": 15, "effective_controls": 13, "open_issues": 3, "active_exceptions": 2, "breach_clocks_on_time": "100%"}),
            ),
        )

        # ------------------------------------------------------------------
        # 17. M15 IMMUTABLE HASH-CHAINED AUDIT LOG SEED
        # ------------------------------------------------------------------
        seed_events = [
            ("Elena Vance", "executive", "POLICY_BASELINE_APPROVED", "obligation", "OBL-015", None, {"version": "3.0", "status": "active"}, _iso_offset(days=-14)),
            ("Marcus Chen", "compliance", "OBLIGATION_AMENDED", "obligation", "OBL-005", {"version": "2.0"}, {"version": "2.1", "amendment": "Reg. (EU) 2026/1744", "flagged_controls": ["CTL-A05-01"]}, _iso_offset(days=-5)),
            ("Marcus Chen", "compliance", "EXCEPTION_APPROVED", "exception", "EXC-001", {"status": "pending"}, {"status": "approved", "expiry": _date_offset(14)}, _iso_offset(days=-4)),
            ("Policy Engine", "system", "GATE_DECISION_BLOCK", "policy", "POL-004", None, {"asset": "unapproved_hr_export_tmp", "outcome": "BLOCK"}, _iso_offset(hours=-12)),
            ("CCM Runner", "system", "CONTROL_DEFICIENCY_RAISED", "issue", "ISS-001", None, {"control_id": "CTL-A04-01", "severity": "critical"}, _iso_offset(hours=-5)),
            ("Dr. Henrik Lind", "dpo", "BREACH_CLOCK_STARTED", "incident", "INC-001", None, {"gdpr_art_33_deadline": breach_deadline, "records_est": 4120}, breach_awareness),
            ("Sarah Al-Mansoor", "auditor", "AUDITOR_FINDING_RECORDED", "auditor_finding", "AUD-F-003", None, {"control_id": "CTL-A05-01", "rating": "needs_improvement"}, _iso_offset(hours=-3)),
        ]
        for ev in seed_events:
            append_audit_log(conn, *ev)

        conn.commit()
    finally:
        conn.close()

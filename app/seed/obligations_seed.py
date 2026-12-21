"""M01 Obligations, Applicability Matrix, and Contractual Obligations Seed Module."""

from __future__ import annotations

import sqlite3

from app.core.crypto import utc_offset_date, utc_offset_iso


def seed_obligations(conn: sqlite3.Connection, now: str) -> None:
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
        ("OBL-013", "Enterprise Cloud Data Processing Addendum (DPA) — CloudLake Corp", "Master DPA Schedule 4 (GDPR Art. 28)", "Clause 4.2, 6.1, 9.3", "contractual", "EU / US", "2025-03-01", utc_offset_date(42), "Customer & Transaction datasets hosted in EU-West Databricks/Lakehouse", "Marcus Chen", "1.0", "active", "EU data residency enforcement, sub-processor restriction, and 24-hour sub-processor breach notification.", ""),
        ("OBL-014", "HIPAA Business Associate Agreement — HealthAnalytics Partner", "45 CFR 164.504(e) BAA", "Sec. 2(b)-(e)", "contractual", "US", "2025-06-15", utc_offset_date(180), "PHI-tagged claims and clinical datasets", "Dr. Henrik Lind", "1.0", "active", "Safeguards for PHI, minimum necessary access, encryption at rest/transit, and breach reporting.", ""),
        ("OBL-015", "Internal Enterprise Data Classification & Masking Policy", "AssureIQ Policy POL-EDP-04", "Sections 3.1–5.4", "internal", "Global", "2026-01-01", None, "All EDP catalogs, non-production workspaces, and consumption views", "Elena Vance", "3.0", "active", "Mandatory classification before grant issuance and automatic dynamic masking of Restricted/PII columns.", ""),
        ("OBL-016", "EU AI Act Transparency & Synthetic Output Watermarking", "Regulation (EU) 2024/1689 (EU AI Act)", "Art. 50(1)-(4)", "regulatory", "EU / EEA", "2026-08-02", None, "Customer-facing GenAI assistants and synthetic content pipelines", "Marcus Chen", "1.0", "active", "Machine-readable marking of synthetic outputs and explicit user disclosure of AI interaction.", "Newly scoped — control mapping pending design."),
    ]
    for o in obligations:
        conn.execute(
            """INSERT INTO obligations (id, title, source_document, clause, obligation_type, jurisdiction,
               effective_date, expiry_date, applicability_criteria, owner, version, status, summary,
               amendment_notes, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (*o, utc_offset_iso(days=-90), now),
        )
        conn.execute(
            """INSERT INTO obligation_versions (obligation_id, version, change_summary, effective_date, changed_by, changed_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (o[0], o[10], o[13] or "Initial baseline adoption", o[6], o[9], utc_offset_iso(days=-15)),
        )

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
    conn.executemany(
        """INSERT INTO applicability (id, obligation_id, legal_entity, domain, data_category, role, rationale, approver)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        applicability_rows,
    )

    contracts = [
        ("CTR-001", "CloudLake Corp (Databricks/Lakehouse)", "DPA", "Art. 28 EU residency, sub-processor notice, encryption, 24h breach alert", "customer_profiles_curated, transactions_eu_gold", utc_offset_date(42), "Marcus Chen", "active"),
        ("CTR-002", "HealthAnalytics Partners LLC", "BAA", "45 CFR 164.504(e) PHI minimum necessary, encryption, 48h incident notice", "phi_claims_curated", utc_offset_date(180), "Dr. Henrik Lind", "active"),
        ("CTR-003", "EuroCredit Bureau AG", "DSA", "Purpose limitation strictly to credit underwriting; zero AI resale; 24-month retention", "credit_bureau_features_gold", utc_offset_date(19), "Priya Nair", "active"),
        ("CTR-004", "FinRisk Executive Analytics SLA", "SLA", "T+1 06:00 UTC risk aggregation delivery; 99.95% reconciliation accuracy", "bcbs_risk_agg_gold", utc_offset_date(290), "Priya Nair", "active"),
    ]
    conn.executemany(
        """INSERT INTO contract_obligations (id, counterparty, agreement_type, clauses, linked_datasets, expiry_date, owner, status)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        contracts,
    )

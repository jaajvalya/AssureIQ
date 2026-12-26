"""M01 Obligations, Applicability Matrix, and Contractual Obligations Seed Module."""

from __future__ import annotations

import sqlite3

from app.core.crypto import utc_offset_date, utc_offset_iso


def seed_obligations(conn: sqlite3.Connection, now: str) -> None:
    obligations = [
        ("OBL-001", "GDPR Lawfulness, Purpose Limitation & Data Minimisation", "Regulation (EU) 2016/679 (GDPR)", "Art. 5(1)(a)-(c), Art. 5(2)", "regulatory", "EU / EEA", "2018-05-25", None, "Applies only if personal data of people in the EU/EEA is processed. Confirm with Legal.", "Marcus Chen", "2.0", "active", "Personal data processed lawfully, collected for explicit purposes, minimised, and demonstrable with evidence.", "Updated purpose-tag checks for the field service assistant."),
        ("OBL-002", "GDPR Security of Processing & Data Protection by Design", "Regulation (EU) 2016/679 (GDPR)", "Art. 25, Art. 32(1)(a)-(d)", "regulatory", "EU / EEA", "2018-05-25", None, "Applies only if EU/EEA personal data is processed; used here as the baseline for all customer data. Confirm with Legal.", "Marcus Chen", "1.4", "active", "Pseudonymisation, encryption, least-privilege ABAC, resilience, and regular effectiveness testing.", ""),
        ("OBL-003", "GDPR Personal Data Breach Notification (72-Hour Clock)", "Regulation (EU) 2016/679 (GDPR)", "Art. 33, Art. 34", "regulatory", "EU / EEA", "2018-05-25", None, "Applies only to breaches of EU/EEA personal data; US state breach laws also apply. Confirm with Legal.", "Dr. Henrik Lind", "1.1", "active", "Notify supervisory authority without undue delay and within 72 hours of awareness where feasible.", ""),
        ("OBL-004", "GDPR Records of Processing Activities & Storage Limitation", "Regulation (EU) 2016/679 (GDPR)", "Art. 5(1)(e), Art. 30", "regulatory", "EU / EEA", "2018-05-25", None, "Applies only if EU/EEA personal data is processed; used here as the retention baseline. Confirm with Legal.", "Dr. Henrik Lind", "1.2", "active", "Maintain RoPA linked to catalog datasets and enforce storage limitation retention deletions.", ""),
        ("OBL-005", "EU AI Act Data & Data Governance for High-Risk AI", "Regulation (EU) 2024/1689 (amended by Reg. 2026/1744)", "Art. 10(2)-(4), Art. 11", "regulatory", "EU / EEA", "2026-08-02", None, "Applies only if an AI system is placed on the EU market and is high-risk; used here as good practice for connected-product AI. Confirm with Legal.", "Marcus Chen", "2.1", "amended", "Data provenance, design choices, representativeness, bias examination, and documented assumptions.", "Amended by Digital Omnibus Reg. (EU) 2026/1744 (OJ L, 24 Jul 2026)."),
        ("OBL-006", "EU AI Act Record-Keeping & Six-Month Deployer Log Retention", "Regulation (EU) 2024/1689 (EU AI Act)", "Art. 12, Art. 26(6)", "regulatory", "EU / EEA", "2026-08-02", None, "Applies only to high-risk AI used in the EU; used here as the log retention baseline. Confirm with Legal.", "Marcus Chen", "1.0", "active", "Automatic event logging over system lifetime; deployers retain logs for at least 6 months (180 days).", ""),
        ("OBL-007", "CCPA / CPRA Consumer Privacy Rights", "California Consumer Privacy Act, as amended by CPRA", "Cal. Civ. Code 1798.100-1798.199", "regulatory", "US (California)", "2023-01-01", None, "Product registration, warranty and connected-device data of California residents. Confirm with Legal.", "Dr. Henrik Lind", "1.1", "active", "Privacy notice, access, deletion and correction requests, opt-out of sale or sharing, and use limited to the stated purpose.", "CPRA amendments operative from January 2023."),
        ("OBL-008", "DOE Water Heater Efficiency Testing & Certification Records", "10 CFR Parts 429 and 430 (US Department of Energy)", "Part 429 (certification), Part 430 (standards and test procedures)", "regulatory", "US", "2029-05-06", None, "Consumer water heater models sold in the US. Date shown is the compliance date of the amended standards; current standards already apply. Confirm current status with Regulatory Affairs.", "Elena Vance", "1.3", "active", "Accurate efficiency test data, certification reports that match the tests, and records kept for each basic model.", ""),
        ("OBL-009", "ISO/IEC 42001:2023 AI Management System & Nonconformity", "ISO/IEC 42001:2023", "Clause 6.1, 8.4, 10.2, Annex A.7", "standard", "Global", "2023-12-18", None, "Connected-product models and the field service assistant (voluntary standard)", "Marcus Chen", "1.0", "active", "Data management for AI systems, corrective action tracking for nonconformities, and continuous improvement.", ""),
        ("OBL-010", "NIST AI RMF 1.0 & CSF 2.0 Governance, Risk & Inventory", "NIST AI 100-1 & NIST CSWP 29", "GOVERN 1.1-2.3, MAP 1.1-4.1, GV.OC-03", "standard", "Global / US", "2024-02-26", None, "Enterprise Data Platform inventory, risk appetite, and AI use-case intake", "Elena Vance", "1.2", "active", "Maintain authoritative asset inventory, define risk tolerances, document intended context and knowledge limits.", ""),
        ("OBL-011", "COSO ICIF & GenAI Internal Control Framework", "COSO ICIF (2013) & COSO GenAI Guidance (2026)", "Principles 9-13, 16-17; GenAI Controls", "standard", "Global / US", "2026-01-15", None, "Data transformations, CI/CD segregation, GenAI prompt/output logging & DLP (voluntary framework)", "Marcus Chen", "2.0", "active", "Preventive/detective controls, segregation of duties, ongoing & separate evaluations, and GenAI prompt DLP.", ""),
        ("OBL-012", "ISO/IEC 38505-1:2026 Governance of Data Accountability", "ISO/IEC 38505-1:2026 (Ed. 2)", "Clauses 5-6 (Evaluate, Direct, Monitor)", "standard", "Global", "2026-08-20", None, "All EDP domains and certified data products", "Elena Vance", "2.0", "active", "Governing-body accountability for data collection, storage, reporting, deciding, distributing and disposing.", "Adopted Edition 2 (Aug 2026) replacing 2017 edition."),
        ("OBL-013", "Cloud Data Platform Data Processing Agreement (sample)", "Cloud data platform DPA (sample contract)", "Clause 4.2, 6.1, 9.3", "contractual", "US", "2025-03-01", utc_offset_date(42), "Homeowner, warranty and connected water heater and HVAC data hosted on the cloud data platform", "Marcus Chen", "1.0", "active", "US data residency, sub-processor restriction, and 24-hour sub-processor breach notification.", ""),
        ("OBL-014", "CPSC Section 15(b) Product Safety Reporting", "Consumer Product Safety Act Section 15(b); 16 CFR Part 1115", "15 U.S.C. 2064(b); 16 CFR 1115.14", "regulatory", "US", "1978-08-07", None, "Consumer water heaters and HVAC products sold in the US. Confirm with Product Safety and Legal.", "Elena Vance", "1.0", "active", "Report to CPSC within 24 hours of obtaining information that reasonably supports a reportable defect or hazard.", ""),
        ("OBL-015", "Internal Enterprise Data Classification & Masking Policy", "Attestra Policy POL-EDP-04", "Sections 3.1-5.4", "internal", "Global", "2026-01-01", None, "All EDP catalogs, non-production workspaces, and consumption views", "Elena Vance", "3.0", "active", "Mandatory classification before grant issuance and automatic dynamic masking of Restricted/PII columns.", ""),
        ("OBL-016", "EPA AIM Act HFC Limits for HVAC Equipment", "American Innovation and Manufacturing Act; 40 CFR Part 84 Subpart B", "Technology transitions (GWP limit of 700 for residential and light commercial AC and heat pumps)", "regulatory", "US", "2025-01-01", None, "Residential and light commercial air conditioning and heat pump products. Confirm current status with Regulatory Affairs.", "Marcus Chen", "1.0", "active", "Use refrigerants within the GWP limit, label equipment, and keep the required records and reports.", "Newly scoped - control mapping pending design."),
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
        ("APP-001", "OBL-001", "Rheem Manufacturing Company", "Homeowner & Warranty", "Personal Data", "Controller", "Only if EU/EEA product registrations are held; to be confirmed", "Dr. Henrik Lind"),
        ("APP-002", "OBL-002", "Rheem Manufacturing Company", "Homeowner & Warranty", "Personal Data", "Controller", "Security baseline for customer and warranty tables", "Marcus Chen"),
        ("APP-003", "OBL-003", "Rheem Manufacturing Company", "Homeowner & Warranty", "Personal Data", "Controller", "72-hour clock used for the sample incident; only for EU/EEA data", "Dr. Henrik Lind"),
        ("APP-004", "OBL-005", "Rheem Manufacturing Company", "Connected Water Heaters & HVAC", "Device + Customer Data", "To be confirmed", "Good practice for warranty failure prediction training data", "Marcus Chen"),
        ("APP-005", "OBL-006", "Rheem Manufacturing Company", "Field Service & Contractors", "Internal + Personal", "To be confirmed", "Minimum 6-month log retention used as the baseline", "Marcus Chen"),
        ("APP-006", "OBL-007", "Rheem Manufacturing Company", "Homeowner & Warranty", "Personal Data", "Business", "Product registrations of California residents", "Dr. Henrik Lind"),
        ("APP-007", "OBL-008", "Rheem Manufacturing Company", "Efficiency & Refrigerant Compliance", "Test & Certification Data", "Manufacturer", "Efficiency certification of consumer water heaters", "Elena Vance"),
        ("APP-008", "OBL-014", "Rheem Manufacturing Company", "Water Heater & HVAC Plants", "Quality & Field Failure Data", "Manufacturer", "Safety reporting from plant tests and field failures", "Elena Vance"),
        ("APP-009", "OBL-011", "Rheem Manufacturing Company", "Efficiency & Refrigerant Compliance", "Controlled Records", "Manufacturer", "Internal control practice for certification and quality data", "Elena Vance"),
        ("APP-010", "OBL-016", "Rheem Manufacturing Company", "Efficiency & Refrigerant Compliance", "Refrigerant Data", "Manufacturer", "HFC limits for air conditioning and heat pump products", "Marcus Chen"),
    ]
    conn.executemany(
        """INSERT INTO applicability (id, obligation_id, legal_entity, domain, data_category, role, rationale, approver)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        applicability_rows,
    )

    contracts = [
        ("CTR-001", "Cloud data platform provider (sample)", "DPA", "US data residency, sub-processor notice, encryption, 24h breach alert", "product_registrations_curated, warranty_claims_gold", utc_offset_date(42), "Marcus Chen", "active"),
        ("CTR-002", "Component supplier (sample)", "SLA", "Supplier quality data for each lot, defect notice within 48h, traceable serial numbers", "plant_quality_tests_curated", utc_offset_date(180), "Priya Nair", "active"),
        ("CTR-003", "Connected device telemetry provider (sample)", "DSA", "Purpose limited to product performance and service; no resale; 24-month retention", "connected_device_features_gold", utc_offset_date(19), "Priya Nair", "active"),
        ("CTR-004", "Product certification reporting SLA (sample)", "SLA", "Certification data ready by 06:00 UTC next day; 99.95% reconciliation accuracy", "doe_efficiency_cert_gold", utc_offset_date(290), "Priya Nair", "active"),
    ]
    conn.executemany(
        """INSERT INTO contract_obligations (id, counterparty, agreement_type, clauses, linked_datasets, expiry_date, owner, status)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        contracts,
    )

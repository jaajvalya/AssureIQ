"""M02 Controls, Mappings, Framework References, M03 Policies & M04 Gate Decisions Seed Module."""

from __future__ import annotations

import json
import sqlite3

from app.core.crypto import utc_offset_iso


def seed_controls_and_policies(conn: sqlite3.Connection, now: str) -> None:
    controls = [
        ("CTL-A01-01", "Mandatory Asset Inventory & Owner Registration", "Ensure every data and AI asset is registered in Unity Catalog with accountable owner and classification before grants are issued.", "preventive", "automated", "Priya Nair", "Continuous", "Verify catalog grant gate rejects unregistered tables; reconcile nightly discovery scan.", "A01", "active", "effective", "1.3", "Priya Nair", "Marcus Chen", utc_offset_iso(hours=-4)),
        ("CTL-A01-02", "Attribute-Based Access Control (ABAC) & Least Privilege", "Enforce tag-driven row/column ABAC policies across all sensitive datasets and perform quarterly access reviews.", "preventive", "automated", "Priya Nair", "Continuous", "Evaluate Unity Catalog ABAC policy coverage and inspect quarterly access recertification records.", "A01", "active", "effective", "2.0", "Priya Nair", "Marcus Chen", utc_offset_iso(hours=-2)),
        ("CTL-A01-03", "Encryption at Rest/Transit & CI/CD Secret Scanning", "Guarantee AES-256 encryption, TLS 1.3 transport, and zero hardcoded secrets in pipeline repositories.", "preventive", "automated", "Priya Nair", "Daily", "Run cloud storage encryption config scan and CI/CD secret scanner audit.", "A01", "active", "effective", "1.1", "Priya Nair", "Marcus Chen", utc_offset_iso(hours=-12)),
        ("CTL-A01-04", "Immutable Audit Logging & 6-Month AI Deployer Retention", "Capture all catalog, pipeline, and AI gateway access events in SIEM with immutable retention >= 180 days.", "detective", "automated", "Priya Nair", "Continuous", "Verify audit log system tables export continuously and retention locks >= 180 days.", "A01", "active", "effective", "1.2", "Priya Nair", "Marcus Chen", utc_offset_iso(hours=-1)),
        ("CTL-A02-01", "Architecture Review Gate & Data Residency Enforcement", "Prevent personal data from landing outside approved US regions and enforce raw/curated/consumption zones.", "preventive", "semi-automated", "Priya Nair", "Per Change", "Validate region tags against storage location policies and verify architecture review sign-off.", "A02", "active", "effective", "1.1", "Priya Nair", "Marcus Chen", utc_offset_iso(days=-3)),
        ("CTL-A03-01", "Automated Dynamic Masking & Pseudonymisation by Tag", "Automatically mask PII and Special Category columns in non-prod and consumption layers based on classification tags.", "preventive", "automated", "Priya Nair", "Continuous", "Simulate non-privileged user query on PII-tagged columns and verify masked output.", "A03", "active", "effective", "2.1", "Priya Nair", "Marcus Chen", utc_offset_iso(hours=-3)),
        ("CTL-A03-02", "Purpose Limitation Enforcement in Data Transformations", "Block downstream pipeline transformations or user queries accessing personal data outside its registered lawful purpose.", "preventive", "automated", "Dr. Henrik Lind", "Continuous", "Verify pipeline purpose tag check against Purpose Registry; inspect rejected requests.", "A03", "active", "partially_effective", "1.4", "Dr. Henrik Lind", "Marcus Chen", utc_offset_iso(hours=-6)),
        ("CTL-A03-03", "Source-to-Target Test & Certification Reconciliation", "Reconcile row counts and efficiency test values between lab systems and certification tables within 0.01% tolerance.", "detective", "automated", "Priya Nair", "Daily", "Inspect automated reconciliation step logs for the certification pipelines.", "A03", "active", "effective", "1.0", "Priya Nair", "Marcus Chen", utc_offset_iso(hours=-8)),
        ("CTL-A04-01", "Pipeline Quality Expectations Gate (Warn / Drop / Fail)", "Enforce automated data quality expectations at ingestion and curated layers, failing runs on critical rule breaches.", "preventive", "automated", "Priya Nair", "Continuous", "Inspect Lakeflow expectation event logs and verify critical failures halt downstream publishing.", "A04", "active", "deficient", "1.5", "Priya Nair", "Marcus Chen", utc_offset_iso(hours=-5)),
        ("CTL-A05-01", "AI Training Dataset Representativeness & Bias Gate", "Require statistical bias and representativeness examination before any dataset is approved for training product or safety-related AI.", "preventive", "semi-automated", "Priya Nair", "Per Release", "Verify bias report attachment and 2nd-line approval prior to training pipeline unlock.", "A05", "review_required", "partially_effective", "1.2", "Priya Nair", "Marcus Chen", utc_offset_iso(days=-5)),
        ("CTL-A06-01", "Automated End-to-End Lineage & Provenance Capture", "Capture column-level lineage from external/internal source through transforms to BI reports, features, and AI models.", "detective", "automated", "Priya Nair", "Continuous", "Measure % critical assets with unbroken lineage graph and external dataset provenance intake.", "A06", "active", "effective", "1.3", "Priya Nair", "Marcus Chen", utc_offset_iso(hours=-7)),
        ("CTL-A07-01", "Auto-Classification, RoPA Linkage & Automated Retention", "Auto-classify sensitive columns, link personal-data assets to GDPR Art. 30 RoPA entries, and execute retention deletions.", "detective", "automated", "Dr. Henrik Lind", "Daily", "Reconcile PII tables against RoPA registry and check overdue retention deletion job logs.", "A07", "active", "deficient", "1.6", "Dr. Henrik Lind", "Marcus Chen", utc_offset_iso(hours=-9)),
        ("CTL-A08-01", "Business Glossary, Purpose Registry & AI Assumptions", "Mandate certified glossary definitions, lawful basis entries, and documented data assumptions for all AI and certified data products.", "directive", "manual", "Priya Nair", "Monthly", "Sample certified data products and AI datasheets for complete glossary & assumption metadata.", "A08", "active", "effective", "1.0", "Priya Nair", "Marcus Chen", utc_offset_iso(days=-11)),
        ("CTL-A09-01", "Context Layer Governed Source Allowlist & Access-Aware RAG", "Block unapproved sources from vector/RAG indexing and enforce user-level entitlement filtering at AI retrieval time.", "preventive", "automated", "Priya Nair", "Continuous", "Attempt indexing unapproved source and execute red-team cross-entitlement RAG retrieval tests.", "A09", "active", "effective", "2.0", "Priya Nair", "Marcus Chen", utc_offset_iso(hours=-2)),
        ("CTL-A09-02", "GenAI Gateway Prompt/Context Logging & DLP Leakage Filter", "Inspect prompts and outputs for Restricted/PII leakage via DLP filter and log masked interactions for >= 6 months.", "preventive", "automated", "Priya Nair", "Continuous", "Test DLP gateway with synthetic PII prompt payload and verify audit trace completeness.", "A09", "active", "effective", "1.4", "Priya Nair", "Marcus Chen", utc_offset_iso(hours=-1)),
        ("CTL-A10-01", "Schema Contract & Sensitive-Attribute CI/CD Linter", "Block breaking schema changes and unjustified personal/special-category columns in CI/CD before merge.", "preventive", "automated", "Priya Nair", "Per Commit", "Review CI/CD schema linter execution logs and verify breaking changes require lineage impact review.", "A10", "active", "effective", "1.1", "Priya Nair", "Marcus Chen", utc_offset_iso(hours=-10)),
        ("CTL-ORPH-01", "Legacy Test-Bench CSV Archive Checksum Verification", "Verify SHA-256 checksum on the monthly CSV export from older plant test benches before cold archive.", "detective", "manual", "Priya Nair", "Monthly", "Review monthly archive checksum sign-off sheet.", "A01", "pending_approval", "not_tested", "0.9", "Priya Nair", None, None),
    ]
    for c in controls:
        conn.execute(
            """INSERT INTO controls (id, title, objective, nature, automation_level, owner, frequency,
               test_procedure, platform_area, status, effectiveness, version, approved_by_owner,
               approved_by_second_line, last_tested_at, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (*c, utc_offset_iso(days=-60), now),
        )

    mappings = [
        ("CTL-A01-01", "OBL-010", "full", "Satisfies NIST AI RMF GOVERN 1.6 asset inventory"),
        ("CTL-A01-01", "OBL-012", "full", "Enforces ISO 38505-1 asset ownership accountability"),
        ("CTL-A01-01", "OBL-015", "full", "Enforces internal catalog registration policy"),
        ("CTL-A01-02", "OBL-002", "full", "Implements GDPR Art. 25 & 32 least privilege ABAC"),
        ("CTL-A01-02", "OBL-011", "full", "Implements COSO ICIF P11 technology access controls"),
        ("CTL-A04-01", "OBL-014", "partial", "Flags failed safety-related test data quickly; the 24-hour report itself is a manual step"),
        ("CTL-A01-03", "OBL-002", "full", "Satisfies GDPR Art. 32(1)(a) encryption"),
        ("CTL-A06-01", "OBL-014", "partial", "Traces affected serial numbers from plant tests to registered owners"),
        ("CTL-A01-04", "OBL-006", "full", "Satisfies EU AI Act Art. 12 & 26(6) 6-month log retention"),
        ("CTL-A01-04", "OBL-011", "full", "Satisfies COSO auditability & general IT controls"),
        ("CTL-A02-01", "OBL-002", "partial", "Enforces privacy-by-design zone architecture"),
        ("CTL-A02-01", "OBL-008", "partial", "Keeps certification data in approved, controlled zones"),
        ("CTL-A02-01", "OBL-013", "full", "Enforces the US data residency clause"),
        ("CTL-A03-01", "OBL-002", "full", "Satisfies GDPR Art. 32(1)(a) pseudonymisation & masking"),
        ("CTL-A03-01", "OBL-015", "full", "Directly enforces internal masking policy POL-EDP-04"),
        ("CTL-A03-02", "OBL-001", "full", "Enforces GDPR Art. 5(1)(b)-(c) purpose limitation & minimisation"),
        ("CTL-A03-02", "OBL-007", "partial", "Limits use to the stated purpose; consumer requests are handled separately"),
        ("CTL-A03-03", "OBL-008", "full", "Checks that certification figures match the test results"),
        ("CTL-A04-01", "OBL-005", "partial", "Enforces EU AI Act Art. 10(3) data quality criteria"),
        ("CTL-A04-01", "OBL-008", "full", "Stops incomplete or invalid test data reaching certification reports"),
        ("CTL-A05-01", "OBL-005", "full", "Satisfies EU AI Act Art. 10(2)(f)-(h) representativeness & bias check"),
        ("CTL-A05-01", "OBL-009", "full", "Aligns with ISO/IEC 42001 Annex A.7 AI data quality"),
        ("CTL-A06-01", "OBL-005", "full", "Satisfies EU AI Act Art. 10(2)(b) origin & provenance"),
        ("CTL-A06-01", "OBL-008", "full", "Traces certified figures back to the original tests"),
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
    conn.executemany(
        "INSERT INTO control_obligation_map (control_id, obligation_id, coverage, rationale) VALUES (?, ?, ?, ?)",
        mappings,
    )

    fw_refs = [
        ("CTL-A01-01", "NIST AI RMF 1.0", "GOVERN 1.6", "Mechanisms for inventory of AI & data systems", "https://airc.nist.gov/"),
        ("CTL-A01-01", "ISO/IEC 38505-1:2026", "Clause 5.2", "Accountability for data assets", "https://www.iso.org/standard/87195.html"),
        ("CTL-A01-02", "GDPR", "Art. 32 / Art. 25", "Security of processing & protection by default", "https://eur-lex.europa.eu/"),
        ("CTL-A01-04", "EU AI Act", "Art. 12 / Art. 26(6)", "Automatic record-keeping & 6-month retention", "https://eur-lex.europa.eu/"),
        ("CTL-A03-01", "GDPR", "Art. 32(1)(a)", "Pseudonymisation and dynamic masking", "https://eur-lex.europa.eu/"),
        ("CTL-A03-02", "GDPR", "Art. 5(1)(b)-(c)", "Purpose limitation & data minimisation", "https://eur-lex.europa.eu/"),
        ("CTL-A04-01", "ISO 9001:2015", "Clause 8.6 / 9.1", "Release checks, monitoring and measurement", "https://www.iso.org/standard/62085.html"),
        ("CTL-A05-01", "EU AI Act", "Art. 10(2)(f)-(h)", "Bias examination & representativeness", "https://eur-lex.europa.eu/"),
        ("CTL-A06-01", "EU AI Act", "Art. 10(2)(b)", "Data origin & provenance lineage", "https://eur-lex.europa.eu/"),
        ("CTL-A07-01", "GDPR", "Art. 30 & Art. 5(1)(e)", "RoPA linkage & storage limitation", "https://eur-lex.europa.eu/"),
        ("CTL-A09-01", "OWASP LLM 2026", "LLM02 / LLM08 / LLM09", "Sensitive disclosure & vector access control", "https://genai.owasp.org/"),
        ("CTL-A09-02", "COSO GenAI 2026", "Control Activity 4.2", "Prompt/output logging & DLP gateway", "https://www.coso.org/"),
        ("CTL-A10-01", "COSO ICIF", "Principle 9", "Change assessment & schema contracts", "https://www.coso.org/"),
    ]
    conn.executemany(
        "INSERT INTO framework_refs (control_id, framework, clause_id, title, link) VALUES (?, ?, ?, ?, ?)",
        fw_refs,
    )

    policies = [
        ("POL-001", "PII Dynamic Masking on Non-Privileged Access", "CTL-A03-01", "OPA/Rego", 'package edp.masking\ndefault allow_raw = false\nallow_raw { input.classification != "PII" }\nallow_raw { input.role in {"dpo", "privileged_etl"} }\naction = "MASK" { not allow_raw }', json.dumps({"rule_type": "masking", "sensitive_tags": ["PII", "Special Category", "PHI"], "allowed_roles": ["dpo", "privileged_etl"]}), "2.1", "Catalog / Grants", "block", "enforced", utc_offset_iso(hours=-1)),
        ("POL-002", "Purpose Limitation Tag Verification", "CTL-A03-02", "OPA/Rego", 'package edp.purpose\ndefault allow = false\nallow { input.requested_purpose in input.asset_allowed_purposes }\ndeny_reason = "Purpose mismatch against GDPR Art. 5(1)(b) registry" { not allow }', json.dumps({"rule_type": "purpose_check", "require_purpose_match": True}), "1.4", "Catalog / Grants, Data Sharing", "block", "enforced", utc_offset_iso(hours=-2)),
        ("POL-003", "Pipeline Critical Data Quality Gate", "CTL-A04-01", "Lakeflow Expectations", "EXPECT critical_null_rate <= 0.001 ON VIOLATION FAIL UPDATE;\nEXPECT schema_drift == 0 ON VIOLATION FAIL UPDATE;\nEXPECT non_critical_format >= 0.98 ON VIOLATION WARN;", json.dumps({"rule_type": "dq_gate", "critical_min_score": 99.0, "warn_min_score": 95.0}), "1.5", "Pipeline Orchestration", "block", "enforced", utc_offset_iso(hours=-1)),
        ("POL-004", "AI Context Layer (RAG) Approved Source Allowlist", "CTL-A09-01", "OPA/Rego", 'package edp.context_layer\ndefault allow_index = false\nallow_index { input.ai_context_approved == true; input.owner != ""; input.classification != "Unclassified" }', json.dumps({"rule_type": "context_allowlist", "require_approved_source": True}), "2.0", "AI / Context Ingestion", "block", "enforced", utc_offset_iso(hours=-1)),
        ("POL-005", "CI/CD Schema Contract & Breaking Change Gate", "CTL-A10-01", "Schema Linter YAML", "rules:\n  - id: no-breaking-drop\n    severity: block\n    check: downstream_consumers == 0 or contract_version_bumped\n  - id: no-unjustified-pii\n    severity: block", json.dumps({"rule_type": "schema_contract", "block_breaking": True}), "1.1", "CI/CD (Pipelines & Schemas)", "block", "enforced", utc_offset_iso(hours=-3)),
        ("POL-006", "US Data Residency Lock", "CTL-A02-01", "OPA/Rego", 'package edp.residency\ndefault allow_transfer = false\nallow_transfer { input.target_region in {"US-East", "US-Central"} }', json.dumps({"rule_type": "residency", "permitted_regions": ["US-East", "US-Central"]}), "1.2", "Data Sharing, Catalog / Grants", "block", "enforced", utc_offset_iso(hours=-4)),
        ("POL-007", "GenAI Gateway Prompt & Output PII DLP Filter", "CTL-A09-02", "Gateway DLP Rego", "package edp.genai_dlp\ndefault allow = true\nblock { contains_unmasked_pii(input.prompt) }\nblock { contains_restricted_secret(input.output) }", json.dumps({"rule_type": "genai_dlp", "blocked_patterns": ["SSN", "IBAN", "SECRET_KEY", "UNMASKED_PII"]}), "1.4", "AI / Context Ingestion", "quarantine", "enforced", utc_offset_iso(hours=-1)),
    ]
    for p in policies:
        conn.execute(
            """INSERT INTO policies (id, name, control_id, rule_language, rule_definition, rule_json, version,
               enforcement_points, severity, status, last_evaluated_at, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (*p, utc_offset_iso(days=-45)),
        )


def seed_gate_decisions(conn: sqlite3.Connection) -> None:
    decisions = [
        ("GD-001", "POL-001", "2.1", "Catalog / Grants", "analyst_warranty@pramaan.io", "product_registrations_curated", "ALLOW", "Dynamic masking applied to PII columns (email, phone) for non-privileged role", None, 0, 6.4, "EVD-002", utc_offset_iso(hours=-1)),
        ("GD-002", "POL-004", "2.0", "AI / Context Ingestion", "rag_indexer_svc", "unapproved_supplier_export_tmp", "BLOCK", "Source lacks AI context approval and contains unclassified supplier columns", None, 0, 9.1, "EVD-005", utc_offset_iso(hours=-2)),
        ("GD-003", "POL-002", "1.4", "Data Sharing", "marketing_ml_team", "product_registrations_curated", "BLOCK", "Requested purpose 'cross_sell_ai' is not in the purpose registry", None, 0, 5.2, "EVD-002", utc_offset_iso(hours=-3)),
        ("GD-004", "POL-003", "1.5", "Pipeline Orchestration", "pipe_doe_efficiency_cert", "doe_efficiency_cert_gold", "ALLOW", "All critical DQ expectations passed (99.94% >= 99.0%)", None, 0, 11.8, "EVD-004", utc_offset_iso(hours=-5)),
        ("GD-005", "POL-005", "1.1", "CI/CD (Pipelines & Schemas)", "pr_4812_data_eng", "connected_device_features_gold", "BLOCK", "Breaking column removal 'compressor_run_hours' impacts downstream model warranty_failure_xgb_v4", None, 0, 14.3, "EVD-006", utc_offset_iso(hours=-7)),
        ("GD-006", "POL-007", "1.4", "AI / Context Ingestion", "support_agent", "service_assistant_gw", "QUARANTINE", "DLP filter quarantined a prompt containing an unmasked SSN before LLM inference", None, 0, 7.9, "EVD-003", utc_offset_iso(hours=-9)),
        ("GD-007", "POL-006", "1.2", "Data Sharing", "bi_export_eu", "product_registrations_curated", "BLOCK", "Transfer US-East -> EU-West blocked by the US data residency policy", None, 0, 4.8, "EVD-001", utc_offset_iso(hours=-11)),
    ]
    conn.executemany(
        """INSERT INTO gate_decisions (id, policy_id, policy_version, enforcement_point, subject, object_asset,
           outcome, reason, waiver_ref, is_dry_run, latency_ms, evidence_id, timestamp)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        decisions,
    )

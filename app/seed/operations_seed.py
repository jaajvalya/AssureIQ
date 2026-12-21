"""M05-M15 Operations, Evidence, Measures, Exceptions, Issues, Risks, Incidents, Maturity & Governance Seed Module."""

from __future__ import annotations

import json
import sqlite3

from app.core.crypto import sha256_hex, utc_offset_date, utc_offset_iso
from app.db.audit_log import append_audit_log
from app.services.evidence_service import compute_evidence_hash


def seed_evidence(conn: sqlite3.Connection) -> None:
    evidence_seed = [
        ("EVD-001", "Unity Catalog ABAC Policy Coverage Snapshot — Dec 2026", "CTL-A01-02", "OBL-002, OBL-011, OBL-014", "2026-Q4", "AST-001, AST-002, AST-008", "Catalog Snapshot", '{"sensitive_tables": 148, "abac_protected": 145, "coverage_pct": 97.97}', "Unity Catalog Connector", utc_offset_iso(hours=-3), utc_offset_iso(days=27), 365, "valid"),
        ("EVD-002", "Dynamic PII Masking Automated Gate Proof", "CTL-A03-01", "OBL-002, OBL-015", "2026-Q4", "AST-002", "Gate Decision Log", '{"policy": "POL-001", "subject": "analyst_eu", "columns_masked": ["email", "national_id"], "outcome": "MASKED"}', "Policy-as-Code Engine", utc_offset_iso(hours=-4), utc_offset_iso(days=26), 365, "valid"),
        ("EVD-003", "GenAI Gateway 180-Day WORM Log Retention Verification", "CTL-A01-04", "OBL-006, OBL-011", "2026-Q4", "AST-007", "SIEM Retention Report", '{"workspaces_verified": 12, "min_retention_days": 180, "worm_lock": true, "eu_ai_act_art26_6": "compliant"}', "SIEM Export Worker", utc_offset_iso(hours=-6), utc_offset_iso(days=84), 365, "valid"),
        ("EVD-004", "BCBS 239 Daily Risk Reconciliation Log (T+1)", "CTL-A03-03", "OBL-008", "2026-Q4", "AST-005", "Reconciliation Report", '{"source_rows": 4829104, "target_rows": 4829104, "variance_eur": 0.00, "status": "PASS"}', "Lakeflow Pipeline Runner", utc_offset_iso(hours=-8), utc_offset_iso(days=6), 1825, "valid"),
        ("EVD-005", "Access-Aware RAG Red-Team Entitlement Test Suite", "CTL-A09-01", "OBL-005, OBL-009, OBL-011", "2026-Q4", "AST-006, AST-007", "Automated Test Output", '{"test_cases": 120, "privilege_escalations": 0, "unapproved_sources_blocked": 3, "groundedness": 0.94}', "AI Security Scanner", utc_offset_iso(hours=-10), utc_offset_iso(days=20), 365, "valid"),
        ("EVD-006", "CI/CD Schema Contract Linter Run #4812", "CTL-A10-01", "OBL-001, OBL-011", "2026-Q4", "AST-002, AST-003", "CI/CD Artifact", '{"prs_scanned": 42, "breaking_changes_blocked": 2, "unjustified_pii_blocked": 1}', "GitHub Actions Webhook", utc_offset_iso(hours=-14), utc_offset_iso(days=16), 365, "valid"),
        ("EVD-007", "End-to-End Column Lineage Completeness Export", "CTL-A06-01", "OBL-005, OBL-008", "2026-Q4", "AST-001, AST-002, AST-003, AST-004, AST-005", "Lineage Graph Export", '{"critical_assets": 64, "complete_lineage": 61, "lineage_breaks": 3}', "OpenLineage Collector", utc_offset_iso(days=-1), utc_offset_iso(days=29), 365, "valid"),
        ("EVD-008", "High-Risk AI Credit Dataset Bias Examination Report (Q2)", "CTL-A05-01", "OBL-005, OBL-009", "2026-Q2", "AST-003", "Bias Audit Report", '{"demographic_parity_diff": 0.042, "equal_opportunity_diff": 0.031, "note": "Requires Q4 re-evaluation post Reg. 2026/1744"}', "ML Governance Team", utc_offset_iso(days=-105), utc_offset_iso(days=-15), 365, "stale"),
        ("EVD-009", "Retention Purge Job Execution Log — Legacy Campaigns", "CTL-A07-01", "OBL-004", "2026-Q3", "AST-009", "Deletion Job Log", '{"tables_scanned": 92, "tables_overdue": 2, "last_purge_status": "PARTIAL_FAIL"}', "Retention Orchestrator", utc_offset_iso(days=-48), utc_offset_iso(days=-18), 365, "stale"),
    ]
    for ev in evidence_seed:
        digest = compute_evidence_hash(ev[0], ev[2], ev[7], ev[8], ev[9])
        conn.execute(
            """INSERT INTO evidence (id, title, control_id, obligation_ids, period, asset_refs, evidence_type,
               payload_content, sha256_hash, collector, collected_at, expires_at, retention_days, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (ev[0], ev[1], ev[2], ev[3], ev[4], ev[5], ev[6], ev[7], digest, ev[8], ev[9], ev[10], ev[11], ev[12]),
        )


def seed_operations_and_governance(conn: sqlite3.Connection, now: str) -> None:
    tests = [
        ("TST-001", "CTL-A01-01", "ongoing", "CCM Automation Engine", utc_offset_iso(hours=-4), "effective", "98.6% of active tables registered with owner; 1 sandbox unregistered table flagged for triage.", "EVD-001", 214, "Unity Catalog API"),
        ("TST-002", "CTL-A01-02", "ongoing", "CCM Automation Engine", utc_offset_iso(hours=-2), "effective", "145/148 sensitive tables protected by ABAC row/column filters (98.0%).", "EVD-001", 148, "Unity Catalog Grants"),
        ("TST-003", "CTL-A03-01", "ongoing", "CCM Automation Engine", utc_offset_iso(hours=-3), "effective", "100% of sampled non-prod queries returned masked PII values.", "EVD-002", 50, "Policy-as-Code Logs"),
        ("TST-004", "CTL-A04-01", "ongoing", "CCM Automation Engine", utc_offset_iso(hours=-5), "deficient", "Critical null-rate expectation failed on staging batch #908 in Retail Banking ingestion pipeline.", "EVD-004", 36, "Lakeflow Event Logs"),
        ("TST-005", "CTL-A05-01", "separate", "Marcus Chen (2nd Line)", utc_offset_iso(days=-5), "warning", "Bias audit evidence is stale (>90 days) and requires refresh under amended EU AI Act Reg. 2026/1744.", "EVD-008", 12, "Manual Sample Review"),
        ("TST-006", "CTL-A07-01", "ongoing", "CCM Automation Engine", utc_offset_iso(hours=-9), "deficient", "Retention deletion job failed to purge legacy_campaign_leads_2021 (64 days past retention).", "EVD-009", 92, "Retention Orchestrator"),
        ("TST-007", "CTL-A09-01", "ongoing", "CCM Automation Engine", utc_offset_iso(hours=-2), "effective", "Zero privilege-escalation retrievals across 120 red-team RAG queries; 100% indexed sources allowlisted.", "EVD-005", 120, "GenAI Gateway Telemetry"),
        ("TST-008", "CTL-A08-01", "separate", "Marcus Chen (2nd Line)", utc_offset_iso(days=-11), "effective", "23/25 certified data products linked to approved business glossary terms and lawful basis.", "EVD-007", 25, "Periodic Control Test"),
    ]
    conn.executemany(
        """INSERT INTO control_tests (id, control_id, test_type, tester, tested_at, result, summary,
           evidence_refs, sample_size, telemetry_source) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        tests,
    )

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
        snap_hash = sha256_hex(json.dumps({"measure_id": m[0], "period": "2026-12", "value": m[19], "source": m[15]}, sort_keys=True))
        conn.execute(
            """INSERT INTO measures (id, name, goal, scope, measure_type, formula, unit, interim_target,
               final_target, target_direction, implementation_evidence, frequency, owner, collector,
               customer, data_source, reporting_format, platform_area, control_id, current_value,
               status, last_computed_at, snapshot_hash)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (*m[:21], utc_offset_iso(hours=-2), snap_hash),
        )
        for idx, val in enumerate(hist):
            st = (
                ("on_target" if val >= m[7] else ("warning" if val >= m[7] - 5 else "breach"))
                if m[9] == "gte"
                else ("on_target" if val <= m[7] else ("warning" if val <= m[7] + 1 else "breach"))
            )
            conn.execute(
                """INSERT INTO measure_values (measure_id, period, value, target, status, computed_at, data_source_snapshot)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (m[0], periods[idx], val, m[8], st, utc_offset_iso(days=-(5 - idx) * 30), json.dumps({"period": periods[idx], "value": val, "source": m[15]})),
            )

    exceptions = [
        ("EXC-001", "CTL-A03-02", "POL-002", "customer_profiles_curated — temporary purpose 'churn_pilot_q4'", "Controlled 30-day executive churn prediction sandbox using pseudonymised customer cohorts.", "Row-level anonymisation + isolated VPC workspace + 2nd-line weekly query audit", "medium", "Priya Nair", "compliance", "Marcus Chen", utc_offset_date(14), "approved"),
        ("EXC-002", "CTL-A02-01", "POL-006", "bcbs_risk_agg_gold — emergency DR failover replica in UK-South", "Temporary cross-region failover testing during EU-Central network maintenance window.", "Customer-managed BYOK encryption + auto-wipe script post-DR test", "high", "Priya Nair", "executive", None, utc_offset_date(25), "pending"),
        ("EXC-003", "CTL-A04-01", "POL-003", "retail_banking_raw — relax non-critical format expectation during core migration", "Legacy COBOL feed produces trailing whitespace in postal code until patch v4.2.", "Downstream trim transform + daily manual reconciliation by steward", "low", "Priya Nair", "compliance", "Marcus Chen", utc_offset_date(4), "approved"),
        ("EXC-004", "CTL-A09-01", "POL-004", "legacy_wiki_docs — temporary RAG indexing prior to metadata backfill", "Waiver expired automatically after 14 days; policy POL-004 re-applied block.", "Manual document review before indexing", "medium", "Priya Nair", "compliance", "Marcus Chen", utc_offset_date(-5), "expired"),
    ]
    conn.executemany(
        """INSERT INTO exceptions (id, control_id, policy_id, scope, justification, compensating_controls,
           residual_risk, requested_by, required_approver_role, approver, expiry_date, status, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        [(*ex, utc_offset_iso(days=-18), now) for ex in exceptions],
    )

    issues = [
        ("ISS-001", "Critical DQ Gate Failure in Retail Banking Ingestion Pipeline", "CCM Control Test (TST-004)", "CTL-A04-01", "A04", "critical", "Priya Nair", utc_offset_date(3), "Fix upstream null-key schema regression in CDC connector and re-run Lakeflow expectation suite.", None, 0, None, 0, "in_progress"),
        ("ISS-002", "Legacy Campaign Table 64 Days Past GDPR Retention Limit", "CCM Control Test (TST-006)", "CTL-A07-01", "A07", "high", "Dr. Henrik Lind", utc_offset_date(-2), "Execute automated purge job on legacy_campaign_leads_2021 or record formal legal hold with DPO evidence.", None, 0, None, 1, "open"),
        ("ISS-003", "Refresh Credit AI Dataset Bias Examination Under Reg. 2026/1744", "Separate Evaluation (TST-005)", "CTL-A05-01", "A05", "high", "Priya Nair", utc_offset_date(10), "Re-run demographic parity & subgroup representativeness audit and attach updated datasheet evidence.", "EVD-008", 0, None, 0, "pending_retest"),
        ("ISS-004", "Unregistered Staging Table Discovered in HR Sandbox", "Discovery Scan (A01)", "CTL-A01-01", "A01", "high", "Priya Nair", utc_offset_date(5), "Quarantine unapproved_hr_export_tmp, assign accountable owner, or purge unauthorized special-category export.", None, 0, None, 0, "open"),
        ("ISS-005", "Remediate 3 Lineage Breaks in Legacy Reporting Views", "Lineage Monitor (A06)", "CTL-A06-01", "A06", "medium", "Priya Nair", utc_offset_date(-10), "Instrument OpenLineage Spark listener on 3 legacy SQL jobs; verified 100% lineage restoration.", "EVD-007", 1, "Marcus Chen", 0, "closed"),
    ]
    conn.executemany(
        """INSERT INTO issues (id, title, source, control_id, platform_area, severity, owner, due_date,
           action_plan, retest_evidence_id, retest_passed, retested_by, escalated, status, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        [(*iss, utc_offset_iso(days=-12), now) for iss in issues],
    )

    risks = [
        ("RSK-001", "Unlawful Retention of Personal Data Beyond Statutory Limits", "Privacy & Regulatory", "A07", "Dr. Henrik Lind", 20, 14, 10, "CTL-A07-01, CTL-A01-01", "% Personal-data assets past retention", 2.2, "%", 0.5, 1.5, "red", "Escalate to DPO & CDO; trigger emergency retention purge or documented legal hold within 48h."),
        ("RSK-002", "Degraded Data Quality Propagating into BCBS 239 & AI Models", "Data Integrity", "A04", "Priya Nair", 20, 12, 10, "CTL-A04-01, CTL-A03-03", "Critical pipeline DQ pass rate", 96.4, "%", 99.0, 97.5, "red", "Halt downstream publishing via Lakeflow fail gate; convene P1 data engineering incident bridge."),
        ("RSK-003", "High-Risk AI Training Data Non-Compliance (EU AI Act Art. 10)", "AI Governance", "A05", "Marcus Chen", 25, 11, 12, "CTL-A05-01, CTL-A06-01", "% High-risk datasets with current bias audit", 83.3, "%", 95.0, 85.0, "yellow", "Freeze model retraining promotion gate until updated bias examination evidence is verified."),
        ("RSK-004", "Unauthorized Sensitive Disclosure via Enterprise GenAI RAG", "AI Security / Context Layer", "A09", "Priya Nair", 25, 6, 8, "CTL-A09-01, CTL-A09-02", "Unauthorized RAG retrieval leaks (30d)", 0.0, "leaks", 0.0, 1.0, "green", "Auto-revoke GenAI gateway index token and trigger SIEM P1 alert on any leak > 0."),
        ("RSK-005", "Cross-Border Data Residency Breach (CloudLake DPA / GDPR Ch. V)", "Contractual & Residency", "A02", "Marcus Chen", 16, 5, 8, "CTL-A02-01, CTL-A01-02", "Unapproved cross-region transfers blocked/missed", 0.0, "missed", 0.0, 0.0, "green", "Enforce default-deny sharing gate POL-006 and alert Legal within 1 hour."),
    ]
    conn.executemany(
        """INSERT INTO risks_kris (id, title, category, platform_area, owner, inherent_score, residual_score,
           appetite_threshold, linked_controls, kri_name, kri_current, kri_unit, kri_green_max,
           kri_yellow_max, kri_status, preplanned_action, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        [(*r, now) for r in risks],
    )

    breach_awareness = utc_offset_iso(hours=-18.5)
    breach_deadline = utc_offset_iso(hours=53.5)
    incidents = [
        ("INC-001", "Misconfigured Export Job Exposed EU Customer Cohort to Staging Bucket", "Personal Data Breach", "critical", 1, breach_awareness, breach_deadline, None, None, "AST-002", 4120, "Dr. Henrik Lind", "contained", "Temporary misconfiguration in staging sync copied 4,120 masked/partially pseudonymised EU customer rows into an internal non-prod bucket for 47 minutes. Access revoked; DPO preparing GDPR Art. 33 supervisory notice."),
        ("INC-002", "DLP Gateway Blocked Unmasked IBAN in GenAI Support Prompt", "Data Leakage Prevention", "medium", 0, utc_offset_iso(hours=-9), None, None, None, "AST-007", 1, "Priya Nair", "closed", "POL-007 automatically quarantined prompt before reaching external LLM endpoint. Zero external data exfiltration."),
        ("INC-003", "Historical: Q3 Partner SFTP Credential Exposure (Notified in 31h)", "Personal Data Breach", "high", 1, utc_offset_iso(days=-45), utc_offset_iso(days=-42), utc_offset_iso(days=-43.7), utc_offset_iso(days=-43.2), "AST-001", 890, "Dr. Henrik Lind", "closed", "Partner SFTP key rotated within 2 hours; supervisory authority notified at 31 hours (within 72h GDPR Art. 33 mandate)."),
    ]
    conn.executemany(
        """INSERT INTO incidents (id, title, incident_type, severity, personal_data_breach, awareness_time,
           authority_deadline, authority_notified_at, individuals_notified_at, affected_assets,
           affected_records_est, owner, status, summary) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        incidents,
    )

    auditor_findings = [
        ("AUD-F-001", "FY26 Q4 Independent EDP Compliance Assurance", "CTL-A07-01", "Retention Enforcement Exception Handling Lacks Automated Legal-Hold Sync", "needs_improvement", "WP-2026-A07-04", "Independent re-performance of retention purge jobs identified 2 legacy tables exceeding storage limitation by >30 days without an automated legal-hold flag from Legal.", "Sarah Al-Mansoor (Internal Audit)", utc_offset_iso(days=-4)),
        ("AUD-F-002", "FY26 Q4 Independent EDP Compliance Assurance", "CTL-A09-01", "GenAI Context Layer Entitlement Isolation Verified Effective", "satisfactory", "WP-2026-A09-01", "Independent red-team sampling of 40 cross-department prompts confirmed Unity Catalog ABAC filters accurately restrict RAG retrieval chunks.", "Sarah Al-Mansoor (Internal Audit)", utc_offset_iso(days=-2)),
        ("AUD-F-003", "FY26 Q4 Independent EDP Compliance Assurance", "CTL-A05-01", "AI Dataset Bias Evidence Not Refreshed After Reg. (EU) 2026/1744 Amendment", "needs_improvement", "WP-2026-A05-02", "Second-line control review cycle lagged regulatory amendment flagging; recommend tying bias datasheet expiry directly to training pipeline gates.", "Sarah Al-Mansoor (Internal Audit)", utc_offset_iso(days=-1)),
    ]
    conn.executemany(
        """INSERT INTO auditor_findings (id, engagement, control_id, title, rating, workpaper_ref,
           finding_detail, auditor, recorded_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        auditor_findings,
    )

    maturity = [
        ("MAT-A01", "A01", "Data Platform Management", 4, 4, "Marcus Chen", utc_offset_date(-15), "Target Tier 4 (Adaptive) achieved across ABAC, encryption, and 6-month immutable logging.", None),
        ("MAT-A02", "A02", "Data Architecture", 3, 4, "Marcus Chen", utc_offset_date(-15), "Automate architecture review policy checks inside Terraform IaC pipelines.", None),
        ("MAT-A03", "A03", "Data Transformations", 3, 4, "Marcus Chen", utc_offset_date(-15), "Expand automated purpose-limitation policy coverage to all legacy Spark batch jobs.", None),
        ("MAT-A04", "A04", "Data Pipelines & Monitoring", 3, 4, "Marcus Chen", utc_offset_date(-15), "Remediate critical DQ gate flakiness on Retail Banking CDC feeds and automate stress runbook drills.", "ISS-001"),
        ("MAT-A05", "A05", "Data Quality", 2, 4, "Marcus Chen", utc_offset_date(-15), "Automate continuous AI representativeness/bias profiling prior to model training.", "ISS-003"),
        ("MAT-A06", "A06", "Lineage", 3, 4, "Marcus Chen", utc_offset_date(-15), "Eliminate remaining manual external-dataset provenance intake forms via API connectors.", None),
        ("MAT-A07", "A07", "Metadata Management", 2, 4, "Dr. Henrik Lind", utc_offset_date(-15), "Automate legal-hold integration with retention deletion jobs and achieve 100% RoPA linkage.", "ISS-002"),
        ("MAT-A08", "A08", "Business Context", 3, 3, "Elena Vance", utc_offset_date(-15), "Maintain >=95% certified product glossary linkage and EU AI Act Art. 10 assumptions.", None),
        ("MAT-A09", "A09", "Context Layer (AI / GenAI)", 4, 4, "Marcus Chen", utc_offset_date(-15), "Access-aware RAG, source allowlisting, and DLP gateway operating at Tier 4 Adaptive.", None),
        ("MAT-A10", "A10", "Data Modeling", 3, 4, "Priya Nair", utc_offset_date(-15), "Extend sensitive-attribute schema linter to cover NoSQL/JSON event payloads.", None),
    ]
    conn.executemany(
        """INSERT INTO maturity_assessments (id, area_code, area_name, current_tier, target_tier, assessor,
           assessed_at, gaps, gap_issue_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        maturity,
    )

    integrations = [
        ("INT-01", "Unity Catalog (Databricks Lakehouse)", "Read assets, tags, grants, lineage; push ABAC policies; ingest audit log tables", "Bi-directional REST API", "connected", utc_offset_iso(hours=-0.1), 14820),
        ("INT-02", "Lakeflow Pipeline Orchestration & DQ", "Read expectation results & event logs; inject inline fail/warn gates", "API / Event Log Stream", "connected", utc_offset_iso(hours=-0.2), 6420),
        ("INT-03", "GitHub Enterprise CI/CD", "Execute schema contract linter & secret scans; block merges on violation", "Pipeline Task / Webhook", "connected", utc_offset_iso(hours=-0.5), 312),
        ("INT-04", "Okta / Microsoft Entra ID", "Users, groups, roles for RBAC/ABAC, SCIM leaver revocation & SoD", "SCIM 2.0 / OIDC", "connected", utc_offset_iso(hours=-0.3), 890),
        ("INT-05", "Microsoft Sentinel / Splunk SIEM", "Stream gate decisions & violations; ingest security & breach incidents", "Kafka Event Stream", "connected", utc_offset_iso(hours=-0.1), 22410),
        ("INT-06", "ServiceNow ITSM", "Bi-directional ticketing for compliance issues, P1 incidents & break-glass", "REST API", "connected", utc_offset_iso(hours=-0.4), 145),
        ("INT-07", "OneTrust Privacy Hub", "Synchronise GDPR Art. 30 RoPA, Art. 35 DPIAs & consent purpose tags", "REST API", "connected", utc_offset_iso(hours=-1.2), 210),
        ("INT-08", "Enterprise GRC / ERM Platform", "Publish residual compliance risks, KRIs & control health roll-up", "REST API", "connected", utc_offset_iso(hours=-2.0), 68),
        ("INT-09", "Icertis Contract Management", "Sync DPA, BAA, DSA & SLA contractual clauses and expiry alerts", "REST API", "connected", utc_offset_iso(hours=-6.0), 19),
        ("INT-10", "Workday HRIS & LMS", "Joiner/leaver access revocation triggers & compliance training status", "REST API", "connected", utc_offset_iso(hours=-1.5), 114),
        ("INT-11", "Enterprise GenAI Gateway & MLflow", "Model/dataset registry links; prompt/context/output logs & DLP alerts", "API / Log Stream", "connected", utc_offset_iso(hours=-0.1), 9840),
        ("INT-12", "Datadog / OpenTelemetry Observability", "Pipeline freshness, SLA latency, volume anomaly & drift alerts", "Metrics API", "connected", utc_offset_iso(hours=-0.2), 4510),
        ("INT-13", "AWS S3 Object Lock (WORM Evidence Store)", "Immutable SHA-256 hashed evidence retention with legal hold support", "S3 Object Lock API", "connected", utc_offset_iso(hours=-0.3), 524),
        ("INT-14", "Power BI / Executive Lakehouse Share", "Publish governed compliance posture datasets for Board analytics", "Delta Sharing / API", "connected", utc_offset_iso(hours=-1.0), 38),
    ]
    conn.executemany(
        """INSERT INTO integrations (id, system_name, purpose, interface_type, status, last_sync_at, events_24h)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        integrations,
    )

    conn.execute(
        """INSERT INTO board_reports (id, report_code, title, audience, generated_by, generated_at, posture_score, summary_json)
           VALUES (?, 'RPT-01', ?, 'Board Audit & Risk Committee', 'Marcus Chen', ?, 91.4, ?)""",
        (
            "BRPT-2026-11",
            "Board Compliance & Risk Summary — November 2026",
            utc_offset_iso(days=-21),
            json.dumps({"obligations": 15, "effective_controls": 13, "open_issues": 3, "active_exceptions": 2, "breach_clocks_on_time": "100%"}),
        ),
    )

    seed_events = [
        ("Elena Vance", "executive", "POLICY_BASELINE_APPROVED", "obligation", "OBL-015", None, {"version": "3.0", "status": "active"}, utc_offset_iso(days=-14)),
        ("Marcus Chen", "compliance", "OBLIGATION_AMENDED", "obligation", "OBL-005", {"version": "2.0"}, {"version": "2.1", "amendment": "Reg. (EU) 2026/1744", "flagged_controls": ["CTL-A05-01"]}, utc_offset_iso(days=-5)),
        ("Marcus Chen", "compliance", "EXCEPTION_APPROVED", "exception", "EXC-001", {"status": "pending"}, {"status": "approved", "expiry": utc_offset_date(14)}, utc_offset_iso(days=-4)),
        ("Policy Engine", "system", "GATE_DECISION_BLOCK", "policy", "POL-004", None, {"asset": "unapproved_hr_export_tmp", "outcome": "BLOCK"}, utc_offset_iso(hours=-12)),
        ("CCM Runner", "system", "CONTROL_DEFICIENCY_RAISED", "issue", "ISS-001", None, {"control_id": "CTL-A04-01", "severity": "critical"}, utc_offset_iso(hours=-5)),
        ("Dr. Henrik Lind", "dpo", "BREACH_CLOCK_STARTED", "incident", "INC-001", None, {"gdpr_art_33_deadline": breach_deadline, "records_est": 4120}, breach_awareness),
        ("Sarah Al-Mansoor", "auditor", "AUDITOR_FINDING_RECORDED", "auditor_finding", "AUD-F-003", None, {"control_id": "CTL-A05-01", "rating": "needs_improvement"}, utc_offset_iso(hours=-3)),
    ]
    for ev in seed_events:
        append_audit_log(conn, *ev)

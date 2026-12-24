"""Seed Enterprise Compliance Framework Configuration (Pillars A, B, C — 12 Domains)."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

FRAMEWORK_TAXONOMY: list[dict[str, Any]] = [
    {
        "code": "A",
        "name": "External Compliance",
        "subtitle": "Statutory regulations, recognized industry standards, and binding counterparty contracts.",
        "domains": [
            {"key": "regulatory_requirements", "name": "Regulatory requirements", "linked_route": "obligations"},
            {"key": "industry_standards", "name": "Industry standards", "linked_route": "controls"},
            {"key": "contractual_obligations", "name": "Contractual obligations", "linked_route": "obligations"},
        ],
    },
    {
        "code": "B",
        "name": "Internal Compliance",
        "subtitle": "Enterprise policies, data governance standards, security baselines, and operating procedures.",
        "domains": [
            {"key": "enterprise_policies", "name": "Enterprise policies", "linked_route": "policies"},
            {"key": "data_governance_standards", "name": "Data governance standards", "linked_route": "edp-areas"},
            {"key": "security_standards", "name": "Security standards", "linked_route": "controls"},
            {"key": "operational_procedures", "name": "Operational procedures", "linked_route": "governance"},
        ],
    },
    {
        "code": "C",
        "name": "Compliance Assurance",
        "subtitle": "Risk & control assessments, independent audits, WORM evidence management, and continuous remediation.",
        "domains": [
            {"key": "risk_assessment", "name": "Risk assessment", "linked_route": "risks"},
            {"key": "control_assessment", "name": "Control assessment", "linked_route": "controls"},
            {"key": "internal_external_audits", "name": "Internal and external audits", "linked_route": "assurance"},
            {"key": "evidence_management", "name": "Evidence management", "linked_route": "evidence"},
            {"key": "remediation_monitoring", "name": "Remediation and monitoring", "linked_route": "monitoring"},
        ],
    },
]

DEFAULT_CONFIG_ITEMS: list[tuple[Any, ...]] = [
    # --- A. External Compliance ---
    (
        "CFG-A1-01", "A", "External Compliance", "regulatory_requirements", "Regulatory requirements", "REG-GDPR",
        "EU GDPR (Regulation 2016/679)",
        "Personal data lawfulness, purpose limitation, Art. 30 RoPA, Art. 32 security, and Art. 33 72-hour breach clock.",
        1, "enforced", "EU / EEA personal data, if any", "Dr. Henrik Lind", "Quarterly",
        {"breach_clock_hours": 72, "dsar_sla_days": 30, "residency_region": "EU/EEA", "dpia_mandatory": True},
        "obligations",
    ),
    (
        "CFG-A1-02", "A", "External Compliance", "regulatory_requirements", "Regulatory requirements", "REG-EUAI",
        "EU AI Act (Regulation 2024/1689)",
        "Used as good practice for product AI; confirm with Legal. Data governance (Art. 10), automatic 6-month deployer logging (Art. 12/26), and Art. 50 GenAI transparency.",
        1, "enforced", "Connected Products & AI + Field Service Assistant", "Marcus Chen", "Quarterly",
        {"deployer_log_retention_days": 180, "annex_iii_gate_enforced": True, "transparency_disclosure": True},
        "obligations",
    ),
    (
        "CFG-A1-03", "A", "External Compliance", "regulatory_requirements", "Regulatory requirements", "REG-CCPA",
        "CCPA / CPRA (California Consumer Privacy)",
        "Privacy notice, access, deletion and correction requests, and opt-out of sale or sharing for California residents.",
        1, "enforced", "Customer & Warranty", "Dr. Henrik Lind", "Semi-Annual",
        {"request_response_days": 45, "opt_out_required": True, "purpose_limit_check": True},
        "obligations",
    ),
    (
        "CFG-A1-04", "A", "External Compliance", "regulatory_requirements", "Regulatory requirements", "REG-PRODUCT",
        "DOE Efficiency & EPA HFC Product Rules",
        "Accurate efficiency test and certification records for water heaters, and refrigerant limits for HVAC equipment.",
        1, "enforced", "Product Compliance", "Elena Vance", "Quarterly",
        {"dq_accuracy_min_pct": 99.5, "refrigerant_gwp_limit": 700, "lineage_completeness_min_pct": 95.0},
        "obligations",
    ),
    (
        "CFG-A2-01", "A", "External Compliance", "industry_standards", "Industry standards", "STD-ISO",
        "ISO/IEC 27001:2022 & ISO/IEC 38505-1:2026",
        "Information security management system (ISMS) and enterprise data governance principles across EDP areas A01–A10.",
        1, "enforced", "Enterprise Data Platform", "Marcus Chen", "Annual",
        {"certification_cycle_months": 12, "soa_control_mapping": True, "surveillance_audit_ready": True},
        "controls",
    ),
    (
        "CFG-A2-02", "A", "External Compliance", "industry_standards", "Industry standards", "STD-NIST",
        "NIST CSF 2.0 & SP 800-55v1 Measures",
        "Four-tier maturity benchmarking across A01–A10 and deterministic continuous compliance metric formulas.",
        1, "enforced", "Enterprise-Wide (A01–A10)", "Marcus Chen", "Quarterly",
        {"target_maturity_tier": 4, "measure_recompute_cadence": "Daily", "auto_gap_issue": True},
        "assurance",
    ),
    (
        "CFG-A2-03", "A", "External Compliance", "industry_standards", "Industry standards", "STD-AIRMF",
        "NIST AI RMF 1.0 & OWASP LLM Top 10 (2026)",
        "RAG access-aware retrieval guardrails, prompt injection filtering, and GenAI output DLP quarantine.",
        1, "enforced", "Context Layer (A09) & GenAI Gateways", "Priya Nair", "Quarterly",
        {"rag_acl_enforcement": True, "prompt_dlp_action": "quarantine", "max_unauthorized_leaks": 0},
        "policies",
    ),
    (
        "CFG-A3-01", "A", "External Compliance", "contractual_obligations", "Contractual obligations", "CTR-DPA",
        "Customer DPAs & Sub-Processor Clauses",
        "Enforces purpose-bound dataset consumption, regional transfer restrictions, and sub-processor registry alignment.",
        1, "enforced", "Customer & Warranty & Shared Curated Tables", "Dr. Henrik Lind", "Quarterly",
        {"expiry_alert_days": 60, "purpose_binding_gate": True, "subprocessor_review_required": True},
        "obligations",
    ),
    (
        "CFG-A3-02", "A", "External Compliance", "contractual_obligations", "Contractual obligations", "CTR-SQA",
        "Supplier Quality Agreements",
        "Lot-level quality data, traceable serial numbers, and defect notice terms for component suppliers.",
        1, "enforced", "Supplier Quality & Manufacturing Quality", "Priya Nair", "Annual",
        {"lot_traceability_required": True, "defect_notice_hours": 48, "expiry_alert_days": 60},
        "obligations",
    ),
    (
        "CFG-A3-03", "A", "External Compliance", "contractual_obligations", "Contractual obligations", "CTR-DSA",
        "Data Sharing Agreements (DSAs) & Quality SLAs",
        "Automated pre-share contract validity check and data freshness/completeness SLA breach alerting.",
        1, "advisory", "External & Inter-Entity Data Shares", "Elena Vance", "Quarterly",
        {"block_expired_dsa": True, "sla_breach_escalation_hours": 4, "watermark_exports": False},
        "obligations",
    ),

    # --- B. Internal Compliance ---
    (
        "CFG-B1-01", "B", "Internal Compliance", "enterprise_policies", "Enterprise policies", "POL-CLASS",
        "POL-EDP-04 Data Classification & Masking Policy",
        "Mandatory sensitivity tagging prior to catalog grant issuance with automatic dynamic PII masking for non-privileged roles.",
        1, "enforced", "All EDP Catalogs & Consumption Views", "Elena Vance", "Semi-Annual",
        {"block_unclassified_grants": True, "default_pii_masking": True, "tag_taxonomy": "Public/Internal/Confidential/Restricted"},
        "policies",
    ),
    (
        "CFG-B1-02", "B", "Internal Compliance", "enterprise_policies", "Enterprise policies", "POL-GENAI",
        "POL-AI-02 Acceptable GenAI & Context Governance Policy",
        "Restricts AI/RAG ingestion to approved context assets, enforces DLP quarantine on unmasked PII prompts, and mandates model cards.",
        1, "enforced", "AI / ML & GenAI Workspaces (A09)", "Marcus Chen", "Quarterly",
        {"approved_context_only": True, "quarantine_pii_prompts": True, "model_card_mandatory": True},
        "policies",
    ),
    (
        "CFG-B1-03", "B", "Internal Compliance", "enterprise_policies", "Enterprise policies", "POL-WAIVER",
        "POL-EXC-01 Exceptions, Waivers & Delegated Authority Policy",
        "Time-boxed risk acceptance with mandatory compensating controls, strict requestor-approver SoD, and automatic expiry.",
        1, "enforced", "Enterprise-Wide", "Marcus Chen", "Annual",
        {"max_waiver_days": 90, "sod_enforced": True, "auto_expire_waivers": True, "high_risk_approver": "CDO / Executive"},
        "exceptions",
    ),
    (
        "CFG-B2-01", "B", "Internal Compliance", "data_governance_standards", "Data governance standards", "DG-CATALOG",
        "Catalog Registration, Stewardship & Discovery Standard",
        "Requires every dataset, feature table, model, and vector index to be registered with owner, steward, and URN before production use.",
        1, "enforced", "All 10 EDP Areas (A01–A10)", "Priya Nair", "Quarterly",
        {"discovery_scan_cadence": "Daily", "auto_issue_on_unregistered": True, "owner_and_steward_required": True},
        "edp-areas",
    ),
    (
        "CFG-B2-02", "B", "Internal Compliance", "data_governance_standards", "Data governance standards", "DG-DQ",
        "Data Quality Gate & End-to-End Lineage Standard",
        "Enforces pipeline DQ thresholds prior to promotion and computes downstream blast radius before schema changes.",
        1, "enforced", "Pipelines (A04), DQ (A05) & Lineage (A06)", "Priya Nair", "Quarterly",
        {"min_dq_pass_rate_pct": 98.5, "auto_issue_on_dq_fail": True, "breaking_change_lineage_check": True},
        "edp-areas",
    ),
    (
        "CFG-B2-03", "B", "Internal Compliance", "data_governance_standards", "Data governance standards", "DG-RET",
        "Retention Schedule, Erasure & Legal Hold Standard",
        "Automates retention expiry enforcement, honors active legal holds, and writes immutable SHA-256 deletion certificates to M07.",
        1, "enforced", "Personal & Regulated Data Stores (A07)", "Dr. Henrik Lind", "Quarterly",
        {"retention_grace_days": 7, "honor_legal_hold": True, "emit_worm_certificate": True},
        "edp-areas",
    ),
    (
        "CFG-B3-01", "B", "Internal Compliance", "security_standards", "Security standards", "SEC-IAM",
        "Zero-Trust IAM, ABAC & Leaver Access Revocation",
        "Enforces attribute-based access control on sensitive tables, periodic access recertification, and <4h leaver revocation.",
        1, "enforced", "Platform Management (A01)", "Priya Nair", "Quarterly",
        {"leaver_revoke_sla_hours": 4, "abac_target_pct": 100, "recertification_cadence": "Quarterly"},
        "controls",
    ),
    (
        "CFG-B3-02", "B", "Internal Compliance", "security_standards", "Security standards", "SEC-CRYPTO",
        "Encryption, KMS Key Rotation & Secret Scanning",
        "Mandates encryption at rest/in transit, vault-managed keys, and CI/CD secret scanning with zero hardcoded credentials.",
        1, "enforced", "Data Architecture (A02) & CI/CD", "Priya Nair", "Semi-Annual",
        {"key_rotation_days": 90, "tls_min_version": "1.3", "block_secrets_in_ci": True},
        "controls",
    ),
    (
        "CFG-B3-03", "B", "Internal Compliance", "security_standards", "Security standards", "SEC-SEG",
        "Environment Segregation & CI/CD Production Promotion",
        "Separates dev/test/prod workspaces and blocks direct unreviewed writes or ad-hoc grants in production environments.",
        1, "enforced", "Production Workspaces (A01/A03)", "Marcus Chen", "Quarterly",
        {"block_direct_prod_changes": True, "ci_cd_promotion_only": True, "immutable_audit_export": True},
        "controls",
    ),
    (
        "CFG-B4-01", "B", "Internal Compliance", "operational_procedures", "Operational procedures", "SOP-REGCHG",
        "SOP-01 Regulatory Change Triage & Impact Assessment",
        "Automatically flags mapped controls as Review Required when a linked obligation is amended and assigns triage SLAs.",
        1, "enforced", "2nd Line Compliance Operations", "Marcus Chen", "Quarterly",
        {"triage_sla_days": 10, "auto_flag_mapped_controls": True, "version_history_retained": True},
        "obligations",
    ),
    (
        "CFG-B4-02", "B", "Internal Compliance", "operational_procedures", "Operational procedures", "SOP-BREACH",
        "SOP-02 Incident Containment & 72-Hour Breach Notification",
        "Triggers statutory countdown timers on personal data breach awareness, notifies DPO, and logs authority filings.",
        1, "enforced", "Incident Response & DPO Office", "Dr. Henrik Lind", "Quarterly",
        {"dpo_notify_sla_minutes": 15, "authority_clock_hours": 72, "post_incident_rca_required": True},
        "risks",
    ),
    (
        "CFG-B4-03", "B", "Internal Compliance", "operational_procedures", "Operational procedures", "SOP-BG",
        "SOP-03 Break-Glass Emergency Override Procedure",
        "Allows emergency override with explicit ticket reference while automatically opening a mandatory post-event review issue.",
        1, "enforced", "Platform SRE & 2nd Line Compliance", "Priya Nair", "Semi-Annual",
        {"max_override_hours": 4, "auto_create_review_issue": True, "audit_alert_immediate": True},
        "policies",
    ),

    # --- C. Compliance Assurance ---
    (
        "CFG-C1-01", "C", "Compliance Assurance", "risk_assessment", "Risk assessment", "ASM-RISK",
        "Enterprise Risk Scoring, Appetite & KRI Thresholds",
        "Monitors inherent vs residual risk scores against board-approved appetite and fires pre-planned actions on Red KRIs.",
        1, "enforced", "Enterprise Risk Register (M10)", "Elena Vance", "Quarterly",
        {"scoring_scale_max": 25, "default_appetite_max": 10, "auto_trigger_on_red_kri": True},
        "risks",
    ),
    (
        "CFG-C1-02", "C", "Compliance Assurance", "risk_assessment", "Risk assessment", "ASM-DPIA",
        "DPIA, Transfer Impact & High-Risk AI Assessments",
        "Mandates privacy and AI impact assessments prior to onboarding new high-risk processing activities or models.",
        1, "enforced", "RoPA (A07) & AI Context Layer (A09)", "Dr. Henrik Lind", "Quarterly",
        {"dpia_before_prod": True, "tia_for_non_eea_transfers": True, "ai_annex_iii_review": True},
        "edp-areas",
    ),
    (
        "CFG-C2-01", "C", "Compliance Assurance", "control_assessment", "Control assessment", "ASM-CTL",
        "Ongoing Automated Testing & Separate Control Evaluations",
        "Executes continuous CCM telemetry checks and periodic independent tests; deficient results auto-open remediation issues.",
        1, "enforced", "Unified Control Library (M02/M05)", "Marcus Chen", "Quarterly",
        {"auto_issue_on_deficiency": True, "second_line_approval_gate": True, "separate_eval_cadence": "Semi-Annual"},
        "monitoring",
    ),
    (
        "CFG-C2-02", "C", "Compliance Assurance", "control_assessment", "Control assessment", "ASM-COV",
        "Obligation Coverage Gap & Orphan Control Verification",
        "Tracks many-to-many obligation coverage, flags unmapped obligations, and surfaces orphan controls for rationalization.",
        1, "enforced", "Control-Obligation Mapping (M02)", "Marcus Chen", "Monthly",
        {"target_obligation_coverage_pct": 100, "flag_orphan_controls": True, "reassess_on_amendment": True},
        "controls",
    ),
    (
        "CFG-C3-01", "C", "Compliance Assurance", "internal_external_audits", "Internal and external audits", "AUD-3LOD",
        "Three Lines Independence & Separate Audit Workpapers",
        "Enforces strict read-only permissions for 3rd-Line Internal Audit on management tables while isolating independent audit findings.",
        1, "enforced", "Internal & External Audit (M13)", "Sarah Al-Mansoor", "Annual",
        {"auditor_readonly_enforced": True, "isolated_workpaper_store": True, "external_auditor_portal_pack": True},
        "assurance",
    ),
    (
        "CFG-C3-02", "C", "Compliance Assurance", "internal_external_audits", "Internal and external audits", "AUD-PACK",
        "RPT-15 Self-Contained Audit Pack & Hash-Chain Proof",
        "Assembles verifiable ZIP audit bundles containing obligations, controls, evidence hashes, findings, and M15 chain verification.",
        1, "enforced", "Board & Regulator Assurance (M13/M15)", "Sarah Al-Mansoor", "Quarterly",
        {"include_hash_chain_proof": True, "default_pack_format": "ZIP", "manifest_sha256_signed": True},
        "assurance",
    ),
    (
        "CFG-C4-01", "C", "Compliance Assurance", "evidence_management", "Evidence management", "EVD-WORM",
        "SHA-256 Tamper-Evident WORM Evidence Vault",
        "Hashes every evidence artifact on ingestion, runs cryptographic tamper verification, and enforces regulatory retention periods.",
        1, "enforced", "Evidence Repository (M07)", "Marcus Chen", "Continuous",
        {"hash_algorithm": "SHA-256", "default_retention_days": 365, "ai_deployer_min_retention_days": 180},
        "evidence",
    ),
    (
        "CFG-C4-02", "C", "Compliance Assurance", "evidence_management", "Evidence management", "EVD-FRESH",
        "Evidence Freshness Monitoring & Automated Recollection",
        "Flags expiring or stale evidence ahead of audit windows and supports automated re-collection from platform connectors.",
        1, "enforced", "Evidence Repository (M07)", "Priya Nair", "Monthly",
        {"expiry_warning_days": 14, "auto_mark_stale": True, "connector_auto_collect": True},
        "evidence",
    ),
    (
        "CFG-C5-01", "C", "Compliance Assurance", "remediation_monitoring", "Remediation and monitoring", "REM-SLA",
        "Issue Remediation SLAs, Escalation & Independent Retest",
        "Enforces severity-based remediation timelines, automatic overdue escalation, and mandatory 2nd-line passed retest before closure.",
        1, "enforced", "Issues & Remediation (M09)", "Marcus Chen", "Weekly",
        {"critical_sla_days": 7, "high_sla_days": 15, "require_independent_retest": True, "sod_closure_enforced": True},
        "issues",
    ),
    (
        "CFG-C5-02", "C", "Compliance Assurance", "remediation_monitoring", "Remediation and monitoring", "REM-CCM",
        "Continuous Control Monitoring, SP 800-55 & Board Reporting",
        "Schedules deterministic metric recomputation, live connector event ingestion, and monthly RPT-01 executive board packs.",
        1, "enforced", "Monitoring (M06) & Reporting (M12)", "Elena Vance", "Monthly",
        {"recompute_cadence": "Hourly", "board_report_cadence": "Monthly", "uat_verification_suite": True},
        "monitoring",
    ),
]


def seed_compliance_config(conn: sqlite3.Connection, now: str) -> None:
    """Populate the Enterprise Compliance Framework Configuration defaults if empty."""
    existing = conn.execute("SELECT COUNT(*) AS c FROM compliance_framework_config").fetchone()["c"]
    if existing > 0:
        return
    rows = [
        (
            item[0], item[1], item[2], item[3], item[4], item[5], item[6], item[7],
            item[8], item[9], item[10], item[11], item[12], json.dumps(item[13]), item[14],
            "Marcus Chen", now,
        )
        for item in DEFAULT_CONFIG_ITEMS
    ]
    conn.executemany(
        """INSERT INTO compliance_framework_config (
               id, pillar_code, pillar_name, domain_key, domain_name, item_code,
               name, description, enabled, enforcement_mode, scope, owner,
               review_cadence, settings_json, linked_route, updated_by, updated_at
           ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        rows,
    )

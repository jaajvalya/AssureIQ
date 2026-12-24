"""Canonical relational DDL schema for all 20 EDP Compliance entities + supporting tables."""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

from app.core.crypto import new_id
from app.db.connection import get_conn

# Ordered in reverse foreign-key dependency order for clean truncation/reset
ALL_TABLES: tuple[str, ...] = (
    "auth_login_attempts",
    "auth_sessions",
    "auth_credentials",
    "edp_governance_decisions",
    "edp_governance_domains",
    "edp_governance_councils",
    "admin_user_favourites",
    "admin_user_groups",
    "admin_users",
    "admin_groups",
    "admin_personas",
    "admin_roles",
    "compliance_framework_config",
    "board_reports",
    "connector_records",
    "edp_area_elements",
    "audit_reports",
    "audit_finding_responses",
    "auditor_findings",
    "audit_engagements",
    "audit_log",
    "maturity_assessments",
    "incidents",
    "risk_history",
    "risks_kris",
    "issues",
    "exceptions",
    "uploaded_files",
    "evidence",
    "control_tests",
    "measure_values",
    "measures",
    "ropa_activities",
    "lineage_edges",
    "assets",
    "gate_decisions",
    "policies",
    "framework_refs",
    "control_obligation_map",
    "controls",
    "contract_obligations",
    "applicability",
    "obligation_versions",
    "obligations",
)

SCHEMA_SQL = """
-- 1. M01 Obligations Register
CREATE TABLE IF NOT EXISTS obligations (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    source_document TEXT NOT NULL,
    clause TEXT NOT NULL,
    obligation_type TEXT NOT NULL CHECK (obligation_type IN ('regulatory', 'standard', 'contractual', 'internal')),
    jurisdiction TEXT NOT NULL,
    effective_date TEXT NOT NULL,
    expiry_date TEXT,
    applicability_criteria TEXT NOT NULL,
    owner TEXT NOT NULL,
    version TEXT NOT NULL DEFAULT '1.0',
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'amended', 'retired')),
    summary TEXT DEFAULT '',
    amendment_notes TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS obligation_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    obligation_id TEXT NOT NULL REFERENCES obligations(id),
    version TEXT NOT NULL,
    change_summary TEXT NOT NULL,
    effective_date TEXT NOT NULL,
    changed_by TEXT NOT NULL,
    changed_at TEXT NOT NULL
);

-- 2. M01 Applicability Matrix
CREATE TABLE IF NOT EXISTS applicability (
    id TEXT PRIMARY KEY,
    obligation_id TEXT NOT NULL REFERENCES obligations(id),
    legal_entity TEXT NOT NULL,
    domain TEXT NOT NULL,
    data_category TEXT NOT NULL,
    role TEXT NOT NULL,
    rationale TEXT NOT NULL,
    approver TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'applicable'
);

-- 18. M01 Contract Obligations (DPAs, BAAs, DSAs, SLAs)
CREATE TABLE IF NOT EXISTS contract_obligations (
    id TEXT PRIMARY KEY,
    counterparty TEXT NOT NULL,
    agreement_type TEXT NOT NULL CHECK (agreement_type IN ('DPA', 'BAA', 'DSA', 'SLA')),
    clauses TEXT NOT NULL,
    linked_datasets TEXT NOT NULL,
    expiry_date TEXT NOT NULL,
    owner TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active'
);

-- 3. M02 Control Library
CREATE TABLE IF NOT EXISTS controls (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    objective TEXT NOT NULL,
    nature TEXT NOT NULL CHECK (nature IN ('preventive', 'detective', 'corrective', 'directive')),
    automation_level TEXT NOT NULL CHECK (automation_level IN ('automated', 'semi-automated', 'manual')),
    owner TEXT NOT NULL,
    frequency TEXT NOT NULL,
    test_procedure TEXT NOT NULL,
    platform_area TEXT NOT NULL,
    control_category TEXT NOT NULL DEFAULT 'compliance' CHECK (control_category IN ('governance', 'compliance')),
    governance_pillar TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'review_required', 'pending_approval', 'draft', 'retired')),
    effectiveness TEXT NOT NULL DEFAULT 'effective' CHECK (effectiveness IN ('effective', 'partially_effective', 'deficient', 'not_tested')),
    version TEXT NOT NULL DEFAULT '1.0',
    approved_by_owner TEXT,
    approved_by_second_line TEXT,
    last_tested_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 4. M02 Control-Obligation Mapping (Many-to-Many)
CREATE TABLE IF NOT EXISTS control_obligation_map (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    control_id TEXT NOT NULL REFERENCES controls(id),
    obligation_id TEXT NOT NULL REFERENCES obligations(id),
    coverage TEXT NOT NULL CHECK (coverage IN ('full', 'partial')),
    rationale TEXT NOT NULL,
    UNIQUE(control_id, obligation_id)
);

-- 5. M02 Framework References
CREATE TABLE IF NOT EXISTS framework_refs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    control_id TEXT NOT NULL REFERENCES controls(id),
    framework TEXT NOT NULL,
    clause_id TEXT NOT NULL,
    title TEXT NOT NULL,
    link TEXT DEFAULT ''
);

-- 6. M03 Policy-as-Code Engine
CREATE TABLE IF NOT EXISTS policies (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    control_id TEXT NOT NULL REFERENCES controls(id),
    rule_language TEXT NOT NULL DEFAULT 'OPA/Rego',
    rule_definition TEXT NOT NULL,
    rule_json TEXT NOT NULL,
    version TEXT NOT NULL DEFAULT '1.0',
    enforcement_points TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('warn', 'quarantine', 'block')),
    status TEXT NOT NULL DEFAULT 'enforced' CHECK (status IN ('enforced', 'dry_run', 'disabled')),
    last_evaluated_at TEXT,
    created_at TEXT NOT NULL
);

-- 7. M04 Enforcement Gate Decisions
CREATE TABLE IF NOT EXISTS gate_decisions (
    id TEXT PRIMARY KEY,
    policy_id TEXT NOT NULL REFERENCES policies(id),
    policy_version TEXT NOT NULL,
    enforcement_point TEXT NOT NULL,
    subject TEXT NOT NULL,
    object_asset TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('ALLOW', 'WARN', 'QUARANTINE', 'BLOCK', 'ALLOW_WITH_WAIVER', 'BREAK_GLASS')),
    reason TEXT NOT NULL,
    waiver_ref TEXT,
    is_dry_run INTEGER NOT NULL DEFAULT 0,
    latency_ms REAL NOT NULL DEFAULT 8.5,
    evidence_id TEXT,
    timestamp TEXT NOT NULL
);

-- 8. A01-A10 Platform Asset Inventory
CREATE TABLE IF NOT EXISTS assets (
    id TEXT PRIMARY KEY,
    urn TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    asset_type TEXT NOT NULL,
    platform_area TEXT NOT NULL,
    domain TEXT NOT NULL,
    owner TEXT NOT NULL,
    steward TEXT NOT NULL,
    classification_tags TEXT NOT NULL,
    purpose_tags TEXT NOT NULL,
    retention_days INTEGER NOT NULL,
    days_past_retention INTEGER NOT NULL DEFAULT 0,
    legal_hold INTEGER NOT NULL DEFAULT 0,
    residency TEXT NOT NULL,
    zone TEXT NOT NULL DEFAULT 'curated',
    registered INTEGER NOT NULL DEFAULT 1,
    abac_protected INTEGER NOT NULL DEFAULT 1,
    dq_score REAL,
    ai_context_approved INTEGER NOT NULL DEFAULT 0,
    ropa_id TEXT,
    created_at TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'manual'
);

-- Lineage Edges (A06 & M11 Blast Radius)
CREATE TABLE IF NOT EXISTS lineage_edges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_asset_id TEXT NOT NULL REFERENCES assets(id),
    target_asset_id TEXT NOT NULL REFERENCES assets(id),
    transformation TEXT NOT NULL,
    pipeline_name TEXT NOT NULL
);

-- 9. A07 Processing Activities (RoPA - GDPR Art. 30)
CREATE TABLE IF NOT EXISTS ropa_activities (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    purposes TEXT NOT NULL,
    legal_basis TEXT NOT NULL,
    data_subject_categories TEXT NOT NULL,
    data_categories TEXT NOT NULL,
    recipients TEXT NOT NULL,
    transfers TEXT NOT NULL,
    retention_period TEXT NOT NULL,
    security_measures TEXT NOT NULL,
    linked_assets TEXT NOT NULL,
    dpia_status TEXT NOT NULL DEFAULT 'completed'
);

-- 10. M06 Measurement & Metric Store (NIST SP 800-55v1)
CREATE TABLE IF NOT EXISTS measures (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    goal TEXT NOT NULL,
    scope TEXT NOT NULL,
    measure_type TEXT NOT NULL CHECK (measure_type IN ('implementation', 'effectiveness', 'efficiency', 'impact')),
    formula TEXT NOT NULL,
    unit TEXT NOT NULL,
    interim_target REAL NOT NULL,
    final_target REAL NOT NULL,
    target_direction TEXT NOT NULL DEFAULT 'gte' CHECK (target_direction IN ('gte', 'lte')),
    implementation_evidence TEXT NOT NULL,
    frequency TEXT NOT NULL,
    owner TEXT NOT NULL,
    collector TEXT NOT NULL,
    customer TEXT NOT NULL,
    data_source TEXT NOT NULL,
    reporting_format TEXT NOT NULL,
    platform_area TEXT NOT NULL,
    control_id TEXT REFERENCES controls(id),
    current_value REAL NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('on_target', 'warning', 'breach')),
    last_computed_at TEXT NOT NULL,
    snapshot_hash TEXT NOT NULL
);

-- 11. M06 Measure Values Time Series
CREATE TABLE IF NOT EXISTS measure_values (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    measure_id TEXT NOT NULL REFERENCES measures(id),
    period TEXT NOT NULL,
    value REAL NOT NULL,
    target REAL NOT NULL,
    status TEXT NOT NULL,
    computed_at TEXT NOT NULL,
    data_source_snapshot TEXT NOT NULL
);

-- 12. M05 Control Tests (Ongoing & Separate Evaluations)
CREATE TABLE IF NOT EXISTS control_tests (
    id TEXT PRIMARY KEY,
    control_id TEXT NOT NULL REFERENCES controls(id),
    test_type TEXT NOT NULL CHECK (test_type IN ('ongoing', 'separate')),
    tester TEXT NOT NULL,
    tested_at TEXT NOT NULL,
    result TEXT NOT NULL CHECK (result IN ('effective', 'deficient', 'warning')),
    summary TEXT NOT NULL,
    evidence_refs TEXT NOT NULL,
    sample_size INTEGER DEFAULT 0,
    telemetry_source TEXT DEFAULT ''
);

-- 13. M07 Evidence Repository (SHA-256 Tamper-Evident)
CREATE TABLE IF NOT EXISTS evidence (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    control_id TEXT NOT NULL REFERENCES controls(id),
    obligation_ids TEXT NOT NULL,
    period TEXT NOT NULL,
    asset_refs TEXT NOT NULL,
    evidence_type TEXT NOT NULL,
    payload_content TEXT NOT NULL,
    sha256_hash TEXT NOT NULL,
    collector TEXT NOT NULL,
    collected_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    retention_days INTEGER NOT NULL DEFAULT 365,
    status TEXT NOT NULL DEFAULT 'valid' CHECK (status IN ('valid', 'stale', 'tampered', 'archived'))
);

-- 14. M08 Exceptions & Waivers
CREATE TABLE IF NOT EXISTS exceptions (
    id TEXT PRIMARY KEY,
    control_id TEXT NOT NULL REFERENCES controls(id),
    policy_id TEXT REFERENCES policies(id),
    scope TEXT NOT NULL,
    justification TEXT NOT NULL,
    compensating_controls TEXT NOT NULL,
    residual_risk TEXT NOT NULL CHECK (residual_risk IN ('low', 'medium', 'high', 'critical')),
    requested_by TEXT NOT NULL,
    required_approver_role TEXT NOT NULL,
    approver TEXT,
    expiry_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected', 'expired', 'revoked')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 15. M09 Issues & Remediation
CREATE TABLE IF NOT EXISTS issues (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    source TEXT NOT NULL,
    control_id TEXT REFERENCES controls(id),
    platform_area TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('critical', 'high', 'medium', 'low')),
    owner TEXT NOT NULL,
    due_date TEXT NOT NULL,
    action_plan TEXT NOT NULL,
    retest_evidence_id TEXT,
    retest_passed INTEGER NOT NULL DEFAULT 0,
    retested_by TEXT,
    escalated INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'in_progress', 'pending_retest', 'closed')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 16. M10 Risk & KRIs
CREATE TABLE IF NOT EXISTS risks_kris (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL,
    platform_area TEXT,
    owner TEXT NOT NULL,
    inherent_likelihood INTEGER CHECK (inherent_likelihood BETWEEN 1 AND 5),
    inherent_impact INTEGER CHECK (inherent_impact BETWEEN 1 AND 5),
    residual_likelihood INTEGER CHECK (residual_likelihood BETWEEN 1 AND 5),
    residual_impact INTEGER CHECK (residual_impact BETWEEN 1 AND 5),
    inherent_score INTEGER NOT NULL,
    residual_score INTEGER NOT NULL,
    appetite_threshold INTEGER NOT NULL,
    treatment TEXT NOT NULL DEFAULT 'mitigate' CHECK (treatment IN ('mitigate', 'accept', 'transfer', 'avoid')),
    linked_controls TEXT NOT NULL DEFAULT '',
    kri_name TEXT,
    kri_current REAL,
    kri_unit TEXT NOT NULL DEFAULT '',
    kri_green_max REAL,
    kri_yellow_max REAL,
    kri_status TEXT CHECK (kri_status IN ('green', 'yellow', 'red')),
    preplanned_action TEXT NOT NULL,
    next_review_date TEXT,
    last_reviewed_at TEXT,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'closed')),
    closure_reason TEXT,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS risk_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    risk_id TEXT NOT NULL REFERENCES risks_kris(id),
    recorded_at TEXT NOT NULL,
    actor TEXT NOT NULL,
    event TEXT NOT NULL CHECK (event IN ('added', 'changed', 'reviewed', 'closed', 'reopened')),
    residual_score INTEGER NOT NULL,
    appetite_threshold INTEGER NOT NULL,
    kri_current REAL,
    kri_status TEXT,
    note TEXT NOT NULL DEFAULT ''
);

-- 17. M11 Incidents & Regulatory Clocks
CREATE TABLE IF NOT EXISTS incidents (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    incident_type TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('critical', 'high', 'medium', 'low')),
    personal_data_breach INTEGER NOT NULL DEFAULT 0,
    awareness_time TEXT NOT NULL,
    authority_deadline TEXT,
    authority_notified_at TEXT,
    individuals_notified_at TEXT,
    affected_assets TEXT NOT NULL,
    affected_records_est INTEGER NOT NULL DEFAULT 0,
    owner TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('investigating', 'contained', 'notified', 'closed')),
    summary TEXT NOT NULL
);

-- 19. M14 Maturity Assessments (NIST CSF 2.0 Tiers 1-4)
CREATE TABLE IF NOT EXISTS maturity_assessments (
    id TEXT PRIMARY KEY,
    area_code TEXT NOT NULL UNIQUE,
    area_name TEXT NOT NULL,
    current_tier INTEGER NOT NULL CHECK (current_tier BETWEEN 1 AND 4),
    target_tier INTEGER NOT NULL CHECK (target_tier BETWEEN 1 AND 4),
    assessor TEXT NOT NULL,
    assessed_at TEXT NOT NULL,
    gaps TEXT NOT NULL,
    gap_issue_id TEXT
);

-- 20. M15 Immutable Hash-Chained Audit Log
CREATE TABLE IF NOT EXISTS audit_log (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    actor TEXT NOT NULL,
    actor_role TEXT NOT NULL,
    action TEXT NOT NULL,
    object_type TEXT NOT NULL,
    object_id TEXT NOT NULL,
    before_json TEXT,
    after_json TEXT,
    timestamp TEXT NOT NULL,
    prev_hash TEXT NOT NULL,
    entry_hash TEXT NOT NULL
);

-- M13 Separate Auditor Findings & Workpapers (NFR-18)
CREATE TABLE IF NOT EXISTS auditor_findings (
    id TEXT PRIMARY KEY,
    engagement TEXT NOT NULL,
    control_id TEXT REFERENCES controls(id),
    title TEXT NOT NULL,
    rating TEXT NOT NULL CHECK (rating IN ('satisfactory', 'needs_improvement', 'unsatisfactory')),
    workpaper_ref TEXT NOT NULL,
    finding_detail TEXT NOT NULL,
    auditor TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    recommendation TEXT NOT NULL DEFAULT '',
    check_note TEXT NOT NULL DEFAULT '',
    checked_by TEXT,
    closed_at TEXT
);

-- Audits and the stage each one has reached; auditor_findings.engagement holds the audit's title
CREATE TABLE IF NOT EXISTS audit_engagements (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL UNIQUE,
    scope TEXT NOT NULL,
    lead_auditor TEXT NOT NULL,
    starts_on TEXT,
    ends_on TEXT,
    stage TEXT NOT NULL DEFAULT 'planning' CHECK (stage IN ('planning', 'fieldwork', 'findings', 'reporting', 'follow_up', 'closed')),
    stage_changed_at TEXT NOT NULL,
    created_at TEXT NOT NULL
);

-- What management will do about a finding, kept apart from the auditor's own record (NFR-18)
CREATE TABLE IF NOT EXISTS audit_finding_responses (
    finding_id TEXT PRIMARY KEY REFERENCES auditor_findings(id),
    action_plan TEXT NOT NULL,
    owner TEXT NOT NULL,
    due_date TEXT NOT NULL,
    responded_by TEXT NOT NULL,
    responded_at TEXT NOT NULL,
    completion_note TEXT NOT NULL DEFAULT '',
    completed_by TEXT,
    completed_at TEXT
);

-- Issued audit reports: a frozen copy with its hash
CREATE TABLE IF NOT EXISTS audit_reports (
    id TEXT PRIMARY KEY,
    engagement_id TEXT NOT NULL REFERENCES audit_engagements(id),
    kind TEXT NOT NULL CHECK (kind IN ('executive', 'technology')),
    opinion TEXT NOT NULL CHECK (opinion IN ('satisfactory', 'needs_improvement', 'unsatisfactory')),
    content_json TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    issued_by TEXT NOT NULL,
    issued_at TEXT NOT NULL
);

-- A01-A10 EDP Area Elements (45 Elements)
CREATE TABLE IF NOT EXISTS edp_area_elements (
    id TEXT PRIMARY KEY,
    area_code TEXT NOT NULL,
    area_name TEXT NOT NULL,
    element_name TEXT NOT NULL,
    enforce_summary TEXT NOT NULL,
    enforced_at TEXT NOT NULL,
    measure_summary TEXT NOT NULL,
    evidence_summary TEXT NOT NULL,
    anchor TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('compliant', 'attention', 'non_compliant')),
    score REAL NOT NULL
);

-- Connectors: settings (never tokens), run history & the records read from each system
CREATE TABLE IF NOT EXISTS connectors (
    id TEXT PRIMARY KEY,
    base_url TEXT NOT NULL DEFAULT '',
    settings_json TEXT NOT NULL DEFAULT '{}',
    schedule_minutes INTEGER NOT NULL DEFAULT 0,
    control_id TEXT NOT NULL DEFAULT '',
    last_evidence_hash TEXT NOT NULL DEFAULT '',
    updated_by TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS connector_runs (
    id TEXT PRIMARY KEY,
    connector_id TEXT NOT NULL REFERENCES connectors(id),
    run_type TEXT NOT NULL CHECK (run_type IN ('test', 'sync')),
    trigger_type TEXT NOT NULL CHECK (trigger_type IN ('manual', 'schedule')),
    triggered_by TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL CHECK (status IN ('running', 'success', 'failed')),
    records_read INTEGER NOT NULL DEFAULT 0,
    records_created INTEGER NOT NULL DEFAULT 0,
    records_updated INTEGER NOT NULL DEFAULT 0,
    records_removed INTEGER NOT NULL DEFAULT 0,
    message TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_connector_runs ON connector_runs (connector_id, started_at);

CREATE TABLE IF NOT EXISTS connector_records (
    connector_id TEXT NOT NULL REFERENCES connectors(id),
    record_type TEXT NOT NULL,
    external_id TEXT NOT NULL,
    title TEXT NOT NULL,
    status TEXT NOT NULL,
    owner TEXT NOT NULL,
    url TEXT NOT NULL,
    source_updated_at TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    linked_type TEXT NOT NULL DEFAULT '',
    linked_id TEXT NOT NULL DEFAULT '',
    present INTEGER NOT NULL DEFAULT 1,
    first_seen_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    PRIMARY KEY (connector_id, record_type, external_id)
);

-- Files added on the Connectors page
CREATE TABLE IF NOT EXISTS uploaded_files (
    id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    purpose TEXT NOT NULL CHECK (purpose IN ('document', 'assets', 'issues')),
    control_id TEXT NOT NULL DEFAULT '',
    evidence_id TEXT REFERENCES evidence(id),
    size_bytes INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    content BLOB NOT NULL,
    result TEXT NOT NULL,
    uploaded_by TEXT NOT NULL,
    uploaded_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_uploaded_files_evidence ON uploaded_files (evidence_id);

-- Application logs shown on the Logs page
CREATE TABLE IF NOT EXISTS app_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    level TEXT NOT NULL,
    category TEXT NOT NULL,
    message TEXT NOT NULL,
    request_id TEXT,
    method TEXT,
    path TEXT,
    status_code INTEGER,
    duration_ms REAL,
    username TEXT,
    ip_address TEXT
);
CREATE INDEX IF NOT EXISTS idx_app_logs_created ON app_logs (created_at);

-- How far each log has been copied to MongoDB
CREATE TABLE IF NOT EXISTS log_export_positions (
    stream TEXT PRIMARY KEY,
    position INTEGER NOT NULL
);

-- Rows changed since they were last copied to MongoDB, noted by triggers while copying is on
CREATE TABLE IF NOT EXISTS mirror_changes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    table_name TEXT NOT NULL,
    row_key TEXT NOT NULL
);

-- Workspace-level facts such as its name and whether it holds sample data
CREATE TABLE IF NOT EXISTS platform_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

-- RPT-01..RPT-15 Archived Board Reports
CREATE TABLE IF NOT EXISTS board_reports (
    id TEXT PRIMARY KEY,
    report_code TEXT NOT NULL,
    title TEXT NOT NULL,
    audience TEXT NOT NULL,
    generated_by TEXT NOT NULL,
    generated_at TEXT NOT NULL,
    posture_score REAL NOT NULL,
    summary_json TEXT NOT NULL
);

-- Enterprise Compliance Framework Configuration (Pillars A, B, C)
CREATE TABLE IF NOT EXISTS compliance_framework_config (
    id TEXT PRIMARY KEY,
    pillar_code TEXT NOT NULL CHECK (pillar_code IN ('A', 'B', 'C')),
    pillar_name TEXT NOT NULL,
    domain_key TEXT NOT NULL,
    domain_name TEXT NOT NULL,
    item_code TEXT NOT NULL,
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    enabled INTEGER NOT NULL DEFAULT 1,
    enforcement_mode TEXT NOT NULL DEFAULT 'enforced' CHECK (enforcement_mode IN ('enforced', 'advisory', 'audit_only', 'disabled')),
    scope TEXT NOT NULL DEFAULT 'Enterprise-Wide',
    owner TEXT NOT NULL,
    review_cadence TEXT NOT NULL DEFAULT 'Quarterly',
    settings_json TEXT NOT NULL DEFAULT '{}',
    linked_route TEXT NOT NULL DEFAULT 'obligations',
    updated_by TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Admin IAM: Roles, Personas, User Groups & Users
CREATE TABLE IF NOT EXISTS admin_roles (
    id TEXT PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    line_of_defense TEXT NOT NULL,
    description TEXT NOT NULL,
    readonly_management INTEGER NOT NULL DEFAULT 0,
    can_approve_second_line INTEGER NOT NULL DEFAULT 0,
    can_approve_high_risk_exception INTEGER NOT NULL DEFAULT 0,
    can_write_auditor_findings INTEGER NOT NULL DEFAULT 0,
    can_manage_admin INTEGER NOT NULL DEFAULT 0,
    permissions_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS admin_personas (
    id TEXT PRIMARY KEY,
    key TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    title TEXT NOT NULL,
    line_of_defense TEXT NOT NULL,
    default_role_id TEXT REFERENCES admin_roles(id),
    accent_color TEXT NOT NULL DEFAULT '#2563EB',
    landing_route TEXT NOT NULL DEFAULT 'home',
    description TEXT NOT NULL DEFAULT '',
    is_system INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS admin_groups (
    id TEXT PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    group_type TEXT NOT NULL DEFAULT 'Functional',
    default_role_id TEXT REFERENCES admin_roles(id),
    owner TEXT NOT NULL,
    edp_scope TEXT NOT NULL DEFAULT 'All Areas (A01-A10)',
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS admin_users (
    id TEXT PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    job_title TEXT NOT NULL,
    department TEXT NOT NULL,
    persona_id TEXT REFERENCES admin_personas(id),
    role_id TEXT REFERENCES admin_roles(id),
    mfa_enabled INTEGER NOT NULL DEFAULT 1,
    sso_provider TEXT NOT NULL DEFAULT 'Okta SAML',
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'suspended', 'offboarded')),
    last_login_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS admin_user_groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL REFERENCES admin_users(id) ON DELETE CASCADE,
    group_id TEXT NOT NULL REFERENCES admin_groups(id) ON DELETE CASCADE,
    added_by TEXT NOT NULL,
    added_at TEXT NOT NULL,
    UNIQUE(user_id, group_id)
);

-- Sign-in: password hashes, sessions (token hashes only) & failed-attempt counters
-- Pages each user keeps at the top of their menu
CREATE TABLE IF NOT EXISTS admin_user_favourites (
    user_id TEXT NOT NULL REFERENCES admin_users(id) ON DELETE CASCADE,
    page TEXT NOT NULL,
    added_at TEXT NOT NULL,
    PRIMARY KEY (user_id, page)
);

CREATE TABLE IF NOT EXISTS auth_credentials (
    user_id TEXT PRIMARY KEY REFERENCES admin_users(id) ON DELETE CASCADE,
    password_hash TEXT NOT NULL,
    must_change_password INTEGER NOT NULL DEFAULT 0,
    password_changed_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS auth_sessions (
    token_hash TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES admin_users(id) ON DELETE CASCADE,
    created_at INTEGER NOT NULL,
    last_seen_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS auth_login_attempts (
    login_key TEXT PRIMARY KEY,
    failed_count INTEGER NOT NULL,
    last_attempt_at INTEGER NOT NULL
);

-- EDP Data Governance: Councils, Domains & Board Decisions
CREATE TABLE IF NOT EXISTS edp_governance_councils (
    id TEXT PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    mandate TEXT NOT NULL,
    chair TEXT NOT NULL,
    cadence TEXT NOT NULL,
    quorum_rule TEXT NOT NULL,
    edp_scope TEXT NOT NULL,
    members_json TEXT NOT NULL DEFAULT '[]',
    last_session_at TEXT,
    next_session_at TEXT,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS edp_governance_domains (
    id TEXT PRIMARY KEY,
    domain_name TEXT NOT NULL UNIQUE,
    executive_sponsor TEXT NOT NULL,
    data_owner TEXT NOT NULL,
    data_steward TEXT NOT NULL,
    compliance_liaison TEXT NOT NULL,
    edp_areas TEXT NOT NULL,
    certification_status TEXT NOT NULL DEFAULT 'certified' CHECK (certification_status IN ('certified', 'provisional', 'at_risk')),
    stewardship_sla_hours INTEGER NOT NULL DEFAULT 24,
    data_products_count INTEGER NOT NULL DEFAULT 1,
    last_attested_at TEXT,
    notes TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS edp_governance_decisions (
    id TEXT PRIMARY KEY,
    council_id TEXT NOT NULL REFERENCES edp_governance_councils(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    decision_type TEXT NOT NULL,
    edp_area TEXT NOT NULL,
    owner TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'approved' CHECK (status IN ('approved', 'in_review', 'deferred')),
    effective_date TEXT NOT NULL,
    rationale TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def _rebuild_if_older(conn: sqlite3.Connection, table: str, newest_column: str) -> bool:
    """Rebuild a table created before newest_column existed, keeping its rows."""
    cols = [row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    if newest_column in cols:
        return False
    create_sql = re.search(rf"CREATE TABLE IF NOT EXISTS ({table} \(.*?\n\);)", SCHEMA_SQL, re.S).group(1)
    names = ", ".join(cols)
    conn.executescript(
        f"""PRAGMA foreign_keys = OFF;
        BEGIN;
        CREATE TABLE new_{create_sql}
        INSERT INTO new_{table} ({names}) SELECT {names} FROM {table};
        DROP TABLE {table};
        ALTER TABLE new_{table} RENAME TO {table};
        COMMIT;
        PRAGMA foreign_keys = ON;"""
    )
    return True


def _upgrade_findings(conn: sqlite3.Connection) -> None:
    """Give older findings their new columns and an audit to belong to."""
    cols = {row["name"] for row in conn.execute("PRAGMA table_info(auditor_findings)").fetchall()}
    for name, definition in (
        ("recommendation", "TEXT NOT NULL DEFAULT ''"), ("check_note", "TEXT NOT NULL DEFAULT ''"),
        ("checked_by", "TEXT"), ("closed_at", "TEXT"),
    ):
        if name not in cols:
            conn.execute(f"ALTER TABLE auditor_findings ADD COLUMN {name} {definition}")
    orphans = conn.execute(
        """SELECT engagement, MIN(recorded_at) AS started, MAX(auditor) AS auditor FROM auditor_findings
           WHERE engagement NOT IN (SELECT title FROM audit_engagements) GROUP BY engagement"""
    ).fetchall()
    for row in orphans:
        conn.execute(
            """INSERT INTO audit_engagements (id, title, scope, lead_auditor, starts_on, stage, stage_changed_at, created_at)
               VALUES (?, ?, 'Not recorded', ?, ?, 'fieldwork', ?, ?)""",
            (new_id("AUD"), row["engagement"], row["auditor"], row["started"][:10], row["started"], row["started"]),
        )


def init_db(db_path: Path | None = None) -> None:
    conn = get_conn(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        conn.execute("DROP TABLE IF EXISTS integrations")  # Held made-up connection statuses; replaced by connectors.
        _rebuild_if_older(conn, "assets", "source")  # Older tables also require a quality score.
        if _rebuild_if_older(conn, "risks_kris", "treatment"):
            # Incidents and breach clocks moved from the risks page to their own page.
            conn.execute("UPDATE compliance_framework_config SET linked_route = 'incidents' WHERE item_code = 'SOP-BREACH'")
            conn.execute("UPDATE admin_personas SET landing_route = 'incidents' WHERE landing_route = 'risks'")
        _upgrade_findings(conn)
        if "ip_address" not in {row["name"] for row in conn.execute("PRAGMA table_info(app_logs)").fetchall()}:
            conn.execute("ALTER TABLE app_logs ADD COLUMN ip_address TEXT")
        cols = {row["name"] for row in conn.execute("PRAGMA table_info(controls)").fetchall()}
        if "control_category" not in cols:
            conn.execute(
                "ALTER TABLE controls ADD COLUMN control_category TEXT NOT NULL DEFAULT 'compliance'"
            )
        if "governance_pillar" not in cols:
            conn.execute(
                "ALTER TABLE controls ADD COLUMN governance_pillar TEXT NOT NULL DEFAULT ''"
            )
        conn.commit()
    finally:
        conn.close()

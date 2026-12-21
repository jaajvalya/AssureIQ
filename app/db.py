"""AssureIQ EDP Compliance Platform — SQLite Data Layer & Cryptographic Integrity.

Implements all 20 Data Entities from EDP_Compliance_Platform_Requirements.md:
1. obligations            (M01)
2. applicability          (M01)
3. controls               (M02)
4. control_obligation_map (M02)
5. framework_refs         (M02)
6. policies               (M03)
7. gate_decisions         (M04)
8. assets                 (A01-A10)
9. ropa_activities        (A07)
10. measures              (M06 - NIST SP 800-55v1)
11. measure_values        (M06)
12. control_tests         (M05)
13. evidence              (M07 - SHA-256 tamper-evident)
14. exceptions            (M08)
15. issues                (M09)
16. risks_kris            (M10)
17. incidents             (M11 - 72h GDPR clock)
18. contract_obligations  (M01)
19. maturity_assessments  (M14 - CSF 2.0 Tiers)
20. audit_log             (M15 - Hash-chained append-only)
Plus supporting tables for auditor_findings (M13), edp_area_elements (A01-A10),
integrations (INT-01..14), board_reports (RPT-01..15), and lineage_edges (A06).
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "assureiq_compliance.db"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_hex(payload: str) -> str:
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def get_conn(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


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

-- Obligation Version History (FR-001, FR-003)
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
    dq_score REAL NOT NULL DEFAULT 98.0,
    ai_context_approved INTEGER NOT NULL DEFAULT 0,
    ropa_id TEXT,
    created_at TEXT NOT NULL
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
    category TEXT NOT NULL,
    platform_area TEXT NOT NULL,
    owner TEXT NOT NULL,
    inherent_score INTEGER NOT NULL,
    residual_score INTEGER NOT NULL,
    appetite_threshold INTEGER NOT NULL,
    linked_controls TEXT NOT NULL,
    kri_name TEXT NOT NULL,
    kri_current REAL NOT NULL,
    kri_unit TEXT NOT NULL,
    kri_green_max REAL NOT NULL,
    kri_yellow_max REAL NOT NULL,
    kri_status TEXT NOT NULL CHECK (kri_status IN ('green', 'yellow', 'red')),
    preplanned_action TEXT NOT NULL,
    updated_at TEXT NOT NULL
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

-- M13 Separate Auditor Findings & Workpapers (Read-Only Separation - NFR-18)
CREATE TABLE IF NOT EXISTS auditor_findings (
    id TEXT PRIMARY KEY,
    engagement TEXT NOT NULL,
    control_id TEXT REFERENCES controls(id),
    title TEXT NOT NULL,
    rating TEXT NOT NULL CHECK (rating IN ('satisfactory', 'needs_improvement', 'unsatisfactory')),
    workpaper_ref TEXT NOT NULL,
    finding_detail TEXT NOT NULL,
    auditor TEXT NOT NULL,
    recorded_at TEXT NOT NULL
);

-- A01-A10 EDP Area Elements (45 Elements from Platform - By Area)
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

-- INT-01..INT-14 Integrations
CREATE TABLE IF NOT EXISTS integrations (
    id TEXT PRIMARY KEY,
    system_name TEXT NOT NULL,
    purpose TEXT NOT NULL,
    interface_type TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('connected', 'degraded', 'configured')),
    last_sync_at TEXT NOT NULL,
    events_24h INTEGER NOT NULL DEFAULT 0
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
"""


def init_db(db_path: Path | None = None) -> None:
    conn = get_conn(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()


def append_audit_log(
    conn: sqlite3.Connection,
    actor: str,
    actor_role: str,
    action: str,
    object_type: str,
    object_id: str,
    before: Any = None,
    after: Any = None,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Append an immutable, hash-chained entry to audit_log (FR-047, NFR-06)."""
    ts = timestamp or utc_now_iso()
    row = conn.execute("SELECT entry_hash FROM audit_log ORDER BY seq DESC LIMIT 1").fetchone()
    prev_hash = row["entry_hash"] if row else "0" * 64
    before_str = json.dumps(before, sort_keys=True) if before is not None else None
    after_str = json.dumps(after, sort_keys=True) if after is not None else None
    canonical = f"{prev_hash}|{actor}|{actor_role}|{action}|{object_type}|{object_id}|{before_str or ''}|{after_str or ''}|{ts}"
    entry_hash = sha256_hex(canonical)
    cur = conn.execute(
        """
        INSERT INTO audit_log (actor, actor_role, action, object_type, object_id, before_json, after_json, timestamp, prev_hash, entry_hash)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (actor, actor_role, action, object_type, object_id, before_str, after_str, ts, prev_hash, entry_hash),
    )
    return {
        "seq": cur.lastrowid,
        "actor": actor,
        "actor_role": actor_role,
        "action": action,
        "object_type": object_type,
        "object_id": object_id,
        "timestamp": ts,
        "prev_hash": prev_hash,
        "entry_hash": entry_hash,
    }


def verify_audit_chain(conn: sqlite3.Connection) -> dict[str, Any]:
    """Verify 100% hash-chain integrity of audit_log (NFR-06)."""
    rows = conn.execute("SELECT * FROM audit_log ORDER BY seq ASC").fetchall()
    prev_hash = "0" * 64
    broken: list[int] = []
    for r in rows:
        canonical = f"{r['prev_hash']}|{r['actor']}|{r['actor_role']}|{r['action']}|{r['object_type']}|{r['object_id']}|{r['before_json'] or ''}|{r['after_json'] or ''}|{r['timestamp']}"
        expected = sha256_hex(canonical)
        if r["prev_hash"] != prev_hash or r["entry_hash"] != expected:
            broken.append(r["seq"])
        prev_hash = r["entry_hash"]
    return {
        "verified": len(broken) == 0,
        "total_entries": len(rows),
        "broken_sequences": broken,
        "head_hash": prev_hash,
        "checked_at": utc_now_iso(),
    }


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return dict(row)


def rows_to_list(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(r) for r in rows]

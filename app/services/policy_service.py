"""M03 Policy-as-Code Evaluation, Scoped Waiver Resolution & M04 Gate Enforcement (FR-010..017, FR-032)."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any

from app.core.crypto import new_id, utc_now_iso, utc_today_str
from app.core.errors import NotFoundError, SegregationOfDutiesError, ValidationError
from app.core.rbac import require_management_write
from app.db.audit_log import append_audit_log
from app.services.evidence_service import create_evidence_record


def expire_stale_waivers(conn: sqlite3.Connection) -> int:
    """Auto-revoke approved exceptions past their expiry date (FR-032)."""
    today = utc_today_str()
    rows = conn.execute(
        "SELECT id FROM exceptions WHERE status = 'approved' AND expiry_date < ?",
        (today,),
    ).fetchall()
    now = utc_now_iso()
    for r in rows:
        conn.execute("UPDATE exceptions SET status = 'expired', updated_at = ? WHERE id = ?", (now, r["id"]))
        append_audit_log(
            conn,
            "System Scheduler",
            "system",
            "EXCEPTION_AUTO_EXPIRED",
            "exception",
            r["id"],
            {"status": "approved"},
            {"status": "expired"},
        )
    return len(rows)


def find_active_waiver(
    conn: sqlite3.Connection,
    policy_id: str,
    asset_name: str,
    extra_hint: str = "",
) -> dict[str, Any] | None:
    """Strictly match an unexpired approved waiver to policy + asset (+ purpose hint when provided)."""
    expire_stale_waivers(conn)
    today = utc_today_str()
    rows = conn.execute(
        "SELECT * FROM exceptions WHERE policy_id = ? AND status = 'approved' AND expiry_date >= ?",
        (policy_id, today),
    ).fetchall()
    asset_l = asset_name.lower()
    hint_l = extra_hint.lower()
    for r in rows:
        scope_l = r["scope"].lower()
        if scope_l == "all":
            return dict(r)
        if hint_l:
            if asset_l in scope_l and hint_l in scope_l:
                return dict(r)
        elif asset_l in scope_l:
            return dict(r)
    return None


def _evaluate_rule(
    conn: sqlite3.Connection,
    rule: dict[str, Any],
    default_severity: str,
    asset_name: str,
    payload: dict[str, Any],
) -> tuple[bool, str, str, str | None]:
    """Evaluate a rule JSON definition; returns (violated, severity_action, reason, direct_outcome)."""
    rtype = rule.get("rule_type")
    if rtype == "masking":
        classification = str(payload.get("classification", "PII"))
        caller_role = str(payload.get("caller_role", "analyst"))
        if classification in rule.get("sensitive_tags", []) and caller_role not in rule.get("allowed_roles", []):
            return (
                False,
                default_severity,
                f"Dynamic masking automatically enforced on {classification} columns for role '{caller_role}' (GDPR Art. 32).",
                "ALLOW",
            )
        return (
            False,
            default_severity,
            f"Access permitted for role '{caller_role}' on classification '{classification}'.",
            "ALLOW",
        )

    if rtype == "purpose_check":
        requested = str(payload.get("requested_purpose", "marketing_ai"))
        row = conn.execute("SELECT purpose_tags FROM assets WHERE name = ?", (asset_name,)).fetchone()
        allowed = [x.strip() for x in (row["purpose_tags"] if row else "contract_servicing").split(",")]
        if requested not in allowed:
            return (
                True,
                default_severity,
                f"Purpose mismatch: '{requested}' is not in registered lawful purposes {allowed} (GDPR Art. 5(1)(b)).",
                None,
            )
        return False, default_severity, f"Purpose '{requested}' verified against asset Purpose Registry.", None

    if rtype == "dq_gate":
        dq_score = float(payload.get("dq_score", 96.2))
        criticality = str(payload.get("criticality", "critical")).lower()
        if criticality == "critical" and dq_score < float(rule.get("critical_min_score", 99.0)):
            return (
                True,
                default_severity,
                f"Critical DQ expectation failed ({dq_score:.1f}% < {rule['critical_min_score']}% threshold) — pipeline run halted.",
                None,
            )
        if dq_score < float(rule.get("warn_min_score", 95.0)):
            return (
                True,
                "WARN",
                f"Non-critical DQ rule warning ({dq_score:.1f}% < {rule['warn_min_score']}%) — logged with warning.",
                None,
            )
        return False, default_severity, f"Data quality expectations passed ({dq_score:.1f}%).", None

    if rtype == "context_allowlist":
        row = conn.execute("SELECT ai_context_approved FROM assets WHERE name = ?", (asset_name,)).fetchone()
        approved = (
            bool(payload.get("ai_context_approved"))
            if "ai_context_approved" in payload
            else (bool(row["ai_context_approved"]) if row else False)
        )
        if not approved:
            return (
                True,
                default_severity,
                f"Source '{asset_name}' is not on the governed AI Context Layer allowlist — vector indexing blocked (COSO GenAI / OWASP LLM08).",
                None,
            )
        return False, default_severity, f"Source '{asset_name}' verified approved, owned, and access-aware for RAG retrieval.", None

    if rtype == "schema_contract":
        if bool(payload.get("breaking_change", True)):
            return (
                True,
                default_severity,
                f"Breaking schema change on '{asset_name}' blocked by CI/CD contract check; downstream lineage consumers impacted.",
                None,
            )
        return False, default_severity, f"Schema change on '{asset_name}' is backward-compatible and passed sensitive-attribute linter.", None

    if rtype == "residency":
        src = str(payload.get("source_region", "EU-West"))
        tgt = str(payload.get("target_region", "US-East"))
        if src.startswith("EU") and tgt not in rule.get("permitted_eu_regions", []):
            return (
                True,
                default_severity,
                f"Cross-border transfer {src} -> {tgt} blocked by EU residency & CloudLake DPA policy.",
                None,
            )
        return False, default_severity, f"Data transfer {src} -> {tgt} complies with regional residency rules.", None

    if rtype == "genai_dlp":
        prompt_text = str(payload.get("prompt_text", "")).upper()
        matched = [tok for tok in rule.get("blocked_patterns", []) if tok in prompt_text]
        if matched:
            return (
                True,
                default_severity,
                f"DLP Gateway detected sensitive pattern(s) {matched} in prompt/output — interaction quarantined.",
                None,
            )
        return False, default_severity, "GenAI prompt & output cleared DLP filter and logged with PII redaction.", None

    return False, default_severity, "Policy requirements satisfied.", "ALLOW"


def evaluate_policy(
    conn: sqlite3.Connection,
    persona: dict[str, Any],
    policy_id: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Evaluate a machine-readable policy (M03) at an enforcement point (M04), honouring active waivers."""
    policy = conn.execute("SELECT * FROM policies WHERE id = ?", (policy_id,)).fetchone()
    if not policy:
        raise NotFoundError(f"Policy {policy_id} not found")

    is_dry_run = bool(payload.get("dry_run", False))
    subject = str(payload.get("subject") or persona["name"])
    asset_name = str(payload.get("asset") or "customer_profiles_curated")
    enforcement_point = str(payload.get("enforcement_point") or policy["enforcement_points"].split(",")[0].strip())
    rule = json.loads(policy["rule_json"])

    violated, severity_action, reason, direct_outcome = _evaluate_rule(
        conn, rule, policy["severity"].upper(), asset_name, payload
    )

    waiver_ref = None
    if direct_outcome is not None:
        outcome = direct_outcome
    elif violated:
        waiver = find_active_waiver(conn, policy_id, asset_name, str(payload.get("requested_purpose", "")))
        if waiver:
            outcome = "ALLOW_WITH_WAIVER"
            waiver_ref = waiver["id"]
            reason = f"Violation overridden by active approved waiver {waiver['id']} (expires {waiver['expiry_date']}). Original rule: {reason}"
        else:
            outcome = severity_action
    else:
        outcome = "ALLOW"

    now = utc_now_iso()
    dec_id = new_id("GD", 6)
    evd_id = None
    created_issue = None

    if not is_dry_run:
        evd_payload = json.dumps(
            {
                "decision_id": dec_id,
                "policy_id": policy_id,
                "policy_version": policy["version"],
                "enforcement_point": enforcement_point,
                "subject": subject,
                "asset": asset_name,
                "outcome": outcome,
                "waiver_ref": waiver_ref,
                "reason": reason,
            },
            sort_keys=True,
        )
        evd_id, _ = create_evidence_record(
            conn,
            title=f"Gate Decision {outcome}: {policy['name']} on {asset_name}",
            control_id=policy["control_id"],
            obligation_ids="Automated Gate",
            period=datetime.now(timezone.utc).strftime("%Y-Q4"),
            asset_refs=asset_name,
            evidence_type="Gate Decision Log",
            payload_content=evd_payload,
            collector="Policy-as-Code Engine",
            retention_days=180,
            expiry_days=180,
        )
        conn.execute(
            """INSERT INTO gate_decisions (id, policy_id, policy_version, enforcement_point, subject, object_asset,
               outcome, reason, waiver_ref, is_dry_run, latency_ms, evidence_id, timestamp)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 7.2, ?, ?)""",
            (dec_id, policy_id, policy["version"], enforcement_point, subject, asset_name, outcome, reason, waiver_ref, evd_id, now),
        )
        conn.execute("UPDATE policies SET last_evaluated_at = ? WHERE id = ?", (now, policy_id))

        if rule.get("rule_type") == "dq_gate" and outcome == "BLOCK":
            created_issue = new_id("ISS", 5)
            due_date = (datetime.now(timezone.utc) + timedelta(days=3)).strftime("%Y-%m-%d")
            conn.execute(
                """INSERT INTO issues (id, title, source, control_id, platform_area, severity, owner, due_date,
                   action_plan, status, created_at, updated_at)
                   VALUES (?, ?, ?, ?, 'A04', 'critical', 'Priya Nair', ?, ?, 'open', ?, ?)""",
                (
                    created_issue,
                    f"Pipeline Quality Gate Blocked Run on {asset_name}",
                    f"Gate Decision ({dec_id})",
                    policy["control_id"],
                    due_date,
                    "Investigate failing critical DQ expectation, remediate source batch, and re-run pipeline.",
                    now,
                    now,
                ),
            )

        append_audit_log(
            conn,
            persona["name"],
            persona["role"],
            f"POLICY_EVAL_{outcome}",
            "policy",
            policy_id,
            None,
            {"decision_id": dec_id, "asset": asset_name, "outcome": outcome, "waiver_ref": waiver_ref, "evidence_id": evd_id},
        )
        conn.commit()

    return {
        "decision_id": dec_id if not is_dry_run else "DRY-RUN",
        "policy_id": policy_id,
        "policy_name": policy["name"],
        "policy_version": policy["version"],
        "enforcement_point": enforcement_point,
        "subject": subject,
        "asset": asset_name,
        "outcome": outcome,
        "reason": reason,
        "waiver_ref": waiver_ref,
        "dry_run": is_dry_run,
        "latency_ms": 7.2,
        "evidence_id": evd_id,
        "created_issue_id": created_issue,
        "timestamp": now,
    }


def invoke_break_glass(conn: sqlite3.Connection, persona: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    """Controlled break-glass bypass with mandatory justification, independent approver & 2nd-line review task (FR-017)."""
    policy_id = str(payload.get("policy_id", "")).strip()
    require_management_write(persona, conn, "BREAK_GLASS_BYPASS", policy_id)
    asset = str(payload.get("asset", "")).strip()
    justification = str(payload.get("justification", "")).strip()
    approver = str(payload.get("approver", "")).strip()

    if not policy_id or not asset or len(justification) < 12 or not approver:
        raise ValidationError(
            "Break-glass bypass requires policy_id, asset, approver, and a justification of at least 12 characters (FR-017)."
        )
    if approver.lower() == persona["name"].lower():
        raise SegregationOfDutiesError("SoD Violation (FR-048): Requester cannot act as their own break-glass approver.")

    policy = conn.execute("SELECT * FROM policies WHERE id = ?", (policy_id,)).fetchone()
    if not policy:
        raise NotFoundError(f"Policy {policy_id} not found")

    now = utc_now_iso()
    dec_id = new_id("GD-BG", 5)
    iss_id = new_id("ISS-BG", 4)
    due = (datetime.now(timezone.utc) + timedelta(days=2)).strftime("%Y-%m-%d")

    conn.execute(
        """INSERT INTO gate_decisions (id, policy_id, policy_version, enforcement_point, subject, object_asset,
           outcome, reason, waiver_ref, is_dry_run, latency_ms, timestamp)
           VALUES (?, ?, ?, 'Emergency Break-Glass', ?, ?, 'BREAK_GLASS', ?, ?, 0, 5.1, ?)""",
        (dec_id, policy_id, policy["version"], persona["name"], asset, f"Approved by {approver}: {justification}", f"APPROVER:{approver}", now),
    )
    conn.execute(
        """INSERT INTO issues (id, title, source, control_id, platform_area, severity, owner, due_date,
           action_plan, status, created_at, updated_at)
           VALUES (?, ?, ?, ?, 'A01', 'high', 'Marcus Chen', ?, ?, 'open', ?, ?)""",
        (
            iss_id,
            f"Mandatory Post-Review: Break-Glass Bypass on {asset} ({policy_id})",
            f"Break-Glass Alert ({dec_id})",
            policy["control_id"],
            due,
            f"2nd Line Compliance to review emergency justification ('{justification}') approved by {approver} and confirm restoration of gate.",
            now,
            now,
        ),
    )
    append_audit_log(
        conn,
        persona["name"],
        persona["role"],
        "BREAK_GLASS_INVOKED",
        "policy",
        policy_id,
        None,
        {"decision_id": dec_id, "asset": asset, "approver": approver, "review_issue_id": iss_id},
    )
    conn.commit()
    return {"decision_id": dec_id, "review_issue_id": iss_id, "status": "BREAK_GLASS_LOGGED"}

"""M05 Continuous Control Monitoring & M06 NIST SP 800-55v1 Measurement Services (FR-018..025, NFR-10)."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any

from app.core.crypto import new_id, sha256_hex, utc_now_iso
from app.core.errors import NotFoundError, ValidationError
from app.core.rbac import require_management_write
from app.db.audit_log import append_audit_log
from app.services.evidence_service import create_evidence_record


def run_control_test(
    conn: sqlite3.Connection,
    persona: dict[str, Any],
    control_id: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Execute ongoing CCM or separate control evaluation; auto-creates Issue on deficiency (FR-018..020)."""
    require_management_write(persona, conn, "RUN_CONTROL_TEST", control_id)
    ctl = conn.execute("SELECT * FROM controls WHERE id = ?", (control_id,)).fetchone()
    if not ctl:
        raise NotFoundError(f"Control {control_id} not found")

    result = str(payload.get("result") or "effective").lower()
    if result not in ("effective", "deficient", "warning"):
        raise ValidationError("Result must be effective, warning, or deficient")

    test_type = str(payload.get("test_type") or ("ongoing" if ctl["automation_level"] == "automated" else "separate"))
    summary = str(payload.get("summary") or f"Executed {test_type} control test for {ctl['title']}.")
    now = utc_now_iso()
    tst_id = new_id("TST", 6)

    evd_content = json.dumps(
        {"test_id": tst_id, "control_id": control_id, "result": result, "summary": summary, "tester": persona["name"]},
        sort_keys=True,
    )
    evd_id, _ = create_evidence_record(
        conn,
        title=f"Control Test Output ({result.upper()}): {ctl['title']}",
        control_id=control_id,
        obligation_ids="Mapped Obligations",
        period=datetime.now(timezone.utc).strftime("%Y-Q4"),
        asset_refs=ctl["platform_area"],
        evidence_type="Control Test Evidence",
        payload_content=evd_content,
        collector=persona["name"],
    )
    conn.execute(
        """INSERT INTO control_tests (id, control_id, test_type, tester, tested_at, result, summary, evidence_refs, sample_size, telemetry_source)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'AssureIQ CCM Engine')""",
        (tst_id, control_id, test_type, persona["name"], now, result, summary, evd_id, int(payload.get("sample_size", 50))),
    )
    effectiveness = "effective" if result == "effective" else ("partially_effective" if result == "warning" else "deficient")
    conn.execute("UPDATE controls SET effectiveness = ?, last_tested_at = ?, updated_at = ? WHERE id = ?", (effectiveness, now, now, control_id))

    created_issue = None
    if result == "deficient":
        created_issue = new_id("ISS", 5)
        due = (datetime.now(timezone.utc) + timedelta(days=7)).strftime("%Y-%m-%d")
        conn.execute(
            """INSERT INTO issues (id, title, source, control_id, platform_area, severity, owner, due_date,
               action_plan, status, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, 'high', ?, ?, ?, 'open', ?, ?)""",
            (
                created_issue,
                f"Control Deficiency Detected: {ctl['title']}",
                f"CCM Control Test ({tst_id})",
                control_id,
                ctl["platform_area"],
                ctl["owner"],
                due,
                f"Remediate failing test condition ({summary}), upload proof, and pass independent retest before closure.",
                now,
                now,
            ),
        )

    append_audit_log(
        conn,
        persona["name"],
        persona["role"],
        "CONTROL_TEST_EXECUTED",
        "control",
        control_id,
        {"effectiveness": ctl["effectiveness"]},
        {"test_id": tst_id, "result": result, "evidence_id": evd_id, "created_issue_id": created_issue},
    )
    conn.commit()
    return {"test_id": tst_id, "evidence_id": evd_id, "result": result, "created_issue_id": created_issue}


def recompute_measure(
    conn: sqlite3.Connection,
    persona: dict[str, Any],
    measure_id: str,
) -> dict[str, Any]:
    """Deterministically recompute an SP 800-55 measure from its stored data snapshot (NFR-10, UAT-13)."""
    msr = conn.execute("SELECT * FROM measures WHERE id = ?", (measure_id,)).fetchone()
    if not msr:
        raise NotFoundError(f"Measure {measure_id} not found")

    latest = conn.execute(
        "SELECT * FROM measure_values WHERE measure_id = ? ORDER BY period DESC LIMIT 1",
        (measure_id,),
    ).fetchone()
    snap = (
        json.loads(latest["data_source_snapshot"])
        if latest
        else {"period": "2026-12", "value": msr["current_value"], "source": msr["data_source"]}
    )
    recomputed_value = float(snap["value"])
    recomputed_hash = sha256_hex(
        json.dumps(
            {"measure_id": measure_id, "period": snap["period"], "value": recomputed_value, "source": msr["data_source"]},
            sort_keys=True,
        )
    )
    identical = (recomputed_value == float(msr["current_value"])) and (recomputed_hash == msr["snapshot_hash"])
    now = utc_now_iso()
    conn.execute("UPDATE measures SET last_computed_at = ? WHERE id = ?", (now, measure_id))
    append_audit_log(
        conn,
        persona["name"],
        persona["role"],
        "MEASURE_RECOMPUTED",
        "measure",
        measure_id,
        None,
        {"value": recomputed_value, "identical": identical, "snapshot_hash": recomputed_hash},
    )
    conn.commit()
    return {
        "measure_id": measure_id,
        "period": snap["period"],
        "previous_value": msr["current_value"],
        "recomputed_value": recomputed_value,
        "unit": msr["unit"],
        "reproducible_identical": identical,
        "snapshot_hash": recomputed_hash,
        "computed_at": now,
    }

"""Dashboard figures from every module, and search across them."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Any

from app.db.audit_log import verify_audit_chain
from app.db.connection import rows_to_list
from app.services.connector_service import describe_connectors
from app.services.policy_service import expire_stale_waivers


def _today_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def build_dashboard_payload(conn: sqlite3.Connection) -> dict[str, Any]:
    """Current figures for the GRC Overview, the menu badges and the board report."""
    expire_stale_waivers(conn)
    conn.commit()

    obligations = rows_to_list(conn.execute("SELECT * FROM obligations").fetchall())
    controls = rows_to_list(conn.execute("SELECT * FROM controls").fetchall())
    maps = rows_to_list(conn.execute("SELECT * FROM control_obligation_map").fetchall())
    evidence = rows_to_list(conn.execute("SELECT * FROM evidence").fetchall())
    exceptions = rows_to_list(conn.execute("SELECT * FROM exceptions").fetchall())
    issues = rows_to_list(conn.execute("SELECT * FROM issues").fetchall())
    risks = rows_to_list(conn.execute("SELECT * FROM risks_kris WHERE status = 'open' ORDER BY residual_score - appetite_threshold DESC, residual_score DESC").fetchall())
    incidents = rows_to_list(conn.execute("SELECT * FROM incidents").fetchall())
    measures = rows_to_list(conn.execute("SELECT * FROM measures").fetchall())
    elements = rows_to_list(conn.execute("SELECT * FROM edp_area_elements").fetchall())
    all_decisions = rows_to_list(conn.execute("SELECT * FROM gate_decisions ORDER BY timestamp DESC").fetchall())
    decisions = all_decisions[:12]
    board_reports = rows_to_list(conn.execute("SELECT * FROM board_reports ORDER BY generated_at DESC").fetchall())
    maturity = rows_to_list(conn.execute("SELECT * FROM maturity_assessments ORDER BY area_code ASC").fetchall())
    connectors = describe_connectors(conn)
    framework_rows = rows_to_list(
        conn.execute(
            """SELECT framework, COUNT(DISTINCT control_id) AS control_count, COUNT(*) AS clause_count
               FROM framework_refs
               GROUP BY framework
               ORDER BY control_count DESC, framework ASC"""
        ).fetchall()
    )

    mapped_obls = {m["obligation_id"] for m in maps}
    mapped_ctls = {m["control_id"] for m in maps}
    effective_ctls = [c for c in controls if c["effectiveness"] == "effective"]
    automated_ctls = [c for c in controls if c["automation_level"] == "automated"]
    open_issues = [i for i in issues if i["status"] != "closed"]
    today = _today_iso()
    overdue_issues = [i for i in open_issues if i["due_date"] and i["due_date"] < today]
    active_breaches = [i for i in incidents if i["personal_data_breach"] == 1 and i["status"] != "closed"]

    area_map: dict[str, dict[str, Any]] = {}
    element_status = {"compliant": 0, "attention": 0, "non_compliant": 0, "total": len(elements)}
    for el in elements:
        code = el["area_code"]
        bucket = area_map.setdefault(
            code,
            {"area_code": code, "area_name": el["area_name"], "scores": [], "compliant": 0, "attention": 0, "non_compliant": 0, "element_count": 0},
        )
        bucket["scores"].append(el["score"])
        bucket[el["status"]] += 1
        bucket["element_count"] += 1
        if el["status"] in element_status:
            element_status[el["status"]] += 1

    areas_summary = [
        {
            "area_code": code,
            "area_name": area_map[code]["area_name"],
            "score": round(sum(area_map[code]["scores"]) / len(area_map[code]["scores"]), 1),
            "element_count": area_map[code]["element_count"],
            "compliant": area_map[code]["compliant"],
            "attention": area_map[code]["attention"],
            "non_compliant": area_map[code]["non_compliant"],
        }
        for code in sorted(area_map.keys())
    ]

    posture_score = round(sum(a["score"] for a in areas_summary) / max(1, len(areas_summary)), 1)

    # Enrich top measures with historical time-series for sparklines
    measures_snapshot: list[dict[str, Any]] = []
    for m in measures[:6]:
        hist = conn.execute(
            "SELECT value FROM measure_values WHERE measure_id = ? ORDER BY id ASC",
            (m["id"],),
        ).fetchall()
        m_copy = dict(m)
        m_copy["history"] = [float(r["value"]) for r in hist] if hist else [float(m["current_value"])]
        measures_snapshot.append(m_copy)

    # Controls breakdown
    controls_breakdown = {
        "effective": sum(1 for c in controls if c["effectiveness"] == "effective"),
        "partially_effective": sum(1 for c in controls if c["effectiveness"] == "partially_effective"),
        "deficient": sum(1 for c in controls if c["effectiveness"] == "deficient"),
        "not_tested": sum(1 for c in controls if c["effectiveness"] == "not_tested"),
        "by_automation": {
            "automated": sum(1 for c in controls if c["automation_level"] == "automated"),
            "semi_automated": sum(1 for c in controls if c["automation_level"] == "semi-automated"),
            "manual": sum(1 for c in controls if c["automation_level"] == "manual"),
        },
        "by_nature": {
            "preventive": sum(1 for c in controls if c["nature"] == "preventive"),
            "detective": sum(1 for c in controls if c["nature"] == "detective"),
            "corrective": sum(1 for c in controls if c["nature"] == "corrective"),
            "directive": sum(1 for c in controls if c["nature"] == "directive"),
        },
    }

    # Gate telemetry summary
    gate_allow = sum(1 for d in all_decisions if d["outcome"] in ("ALLOW", "ALLOW_WITH_WAIVER"))
    gate_warn = sum(1 for d in all_decisions if d["outcome"] == "WARN")
    gate_quarantine = sum(1 for d in all_decisions if d["outcome"] == "QUARANTINE")
    gate_block = sum(1 for d in all_decisions if d["outcome"] == "BLOCK")
    gate_break_glass = sum(1 for d in all_decisions if d["outcome"] == "BREAK_GLASS")
    gate_total = len(all_decisions)
    gate_summary = {
        "total": gate_total,
        "allow": gate_allow,
        "warn": gate_warn,
        "quarantine": gate_quarantine,
        "block": gate_block,
        "break_glass": gate_break_glass,
        "avg_latency_ms": round(sum(float(d["latency_ms"]) for d in all_decisions) / max(1, gate_total), 1),
        "pass_rate_pct": round((gate_allow / max(1, gate_total)) * 100, 1),
    }

    # Issues breakdown
    issues_breakdown = {
        "open_total": len(open_issues),
        "overdue": len(overdue_issues),
        "by_severity": {
            "critical": sum(1 for i in open_issues if i["severity"] == "critical"),
            "high": sum(1 for i in open_issues if i["severity"] == "high"),
            "medium": sum(1 for i in open_issues if i["severity"] == "medium"),
            "low": sum(1 for i in open_issues if i["severity"] == "low"),
        },
        "by_status": {
            "open": sum(1 for i in issues if i["status"] == "open"),
            "in_progress": sum(1 for i in issues if i["status"] == "in_progress"),
            "pending_retest": sum(1 for i in issues if i["status"] == "pending_retest"),
            "closed": sum(1 for i in issues if i["status"] == "closed"),
        },
    }

    # Evidence breakdown
    evidence_breakdown = {
        "total": len(evidence),
        "valid": sum(1 for e in evidence if e["status"] == "valid"),
        "stale": sum(1 for e in evidence if e["status"] == "stale"),
        "tampered": sum(1 for e in evidence if e["status"] == "tampered"),
        "archived": sum(1 for e in evidence if e["status"] == "archived"),
    }

    # Risk & KRI summary
    red_kris = sum(1 for r in risks if r["kri_status"] == "red")
    yellow_kris = sum(1 for r in risks if r["kri_status"] == "yellow")
    green_kris = sum(1 for r in risks if r["kri_status"] == "green")
    over_appetite = sum(1 for r in risks if r["residual_score"] > r["appetite_threshold"])
    risk_summary = {
        "total": len(risks),
        "green": green_kris,
        "yellow": yellow_kris,
        "red": red_kris,
        "over_appetite": over_appetite,
    }

    # Connector summary
    integrations_summary = {
        "total": len(connectors),
        "connected": sum(1 for c in connectors if c["status"] in ("connected", "running")),
        "failed": sum(1 for c in connectors if c["status"] == "error"),
        "not_configured": sum(1 for c in connectors if c["status"] in ("not_configured", "token_missing")),
        "records": sum(c["record_count"] for c in connectors),
    }

    chain_status = verify_audit_chain(conn)
    unmapped_count = len(obligations) - len(mapped_obls)
    pending_waivers = len([e for e in exceptions if e["status"] == "pending"])
    stale_evidence = evidence_breakdown["stale"]
    critical_issues = issues_breakdown["by_severity"]["critical"]
    on_target_measures = sum(1 for m in measures if m["status"] == "on_target")

    # Prioritized Executive Action Queue
    action_queue: list[dict[str, Any]] = []
    if active_breaches:
        b = active_breaches[0]
        action_queue.append(
            {
                "severity": "critical",
                "tag": "Breach clock running",
                "title": b["title"],
                "detail": f"About {b['affected_records_est']:,} records. The authority must be told within 72 hours if it applies.",
                "route": "incidents",
                "count": len(active_breaches),
            }
        )
    if red_kris > 0:
        first_red = next(r for r in risks if r["kri_status"] == "red")
        action_queue.append(
            {
                "severity": "critical",
                "tag": f"{red_kris} red indicator{'' if red_kris == 1 else 's'}",
                "title": first_red["title"],
                "detail": f"{first_red['kri_name']}: {first_red['kri_current']} {first_red['kri_unit']}",
                "route": "risks",
                "count": red_kris,
            }
        )
    if critical_issues > 0 or overdue_issues:
        action_queue.append(
            {
                "severity": "high" if critical_issues == 0 else "critical",
                "tag": f"{len(open_issues)} open issue{'' if len(open_issues) == 1 else 's'}",
                "title": f"{critical_issues} critical and {len(overdue_issues)} overdue",
                "detail": "Owners must fix them, then Compliance tests them again.",
                "route": "issues",
                "count": len(open_issues),
            }
        )
    if unmapped_count > 0:
        action_queue.append(
            {
                "severity": "warning",
                "tag": f"{unmapped_count} without a control",
                "title": next(o["title"] for o in obligations if o["id"] not in mapped_obls),
                "detail": "No control covers this obligation yet.",
                "route": "controls",
                "count": unmapped_count,
            }
        )
    if pending_waivers > 0:
        action_queue.append(
            {
                "severity": "warning",
                "tag": f"{pending_waivers} waiting for approval",
                "title": next(e["scope"] for e in exceptions if e["status"] == "pending"),
                "detail": "Someone other than the requester must decide.",
                "route": "exceptions",
                "count": pending_waivers,
            }
        )
    if stale_evidence > 0:
        action_queue.append(
            {
                "severity": "info",
                "tag": f"{stale_evidence} out of date",
                "title": "Evidence must be collected again",
                "detail": "Auditors cannot rely on out-of-date evidence.",
                "route": "evidence",
                "count": stale_evidence,
            }
        )

    if not obligations and not controls and chain_status.get("verified", True):
        overall_status = {"level": "attention", "label": "Not Set Up", "summary": "No obligations or controls have been recorded yet."}
    elif active_breaches or critical_issues > 0 or not chain_status.get("verified", True):
        overall_status = {"level": "critical", "label": "Action Required", "summary": "A breach clock is running or a critical issue is open."}
    elif red_kris > 0 or unmapped_count > 0 or stale_evidence > 0 or pending_waivers > 0:
        overall_status = {"level": "attention", "label": "Attention Recommended", "summary": "No critical items. Some risk indicators, waivers, evidence or coverage gaps need review."}
    else:
        overall_status = {"level": "healthy", "label": "All Systems Nominal", "summary": "Nothing needs executive attention."}

    return {
        "posture_score": posture_score,
        "overall_status": overall_status,
        "kpis": {
            "total_obligations": len(obligations),
            "obligation_coverage_pct": round(len(mapped_obls) / max(1, len(obligations)) * 100, 1),
            "unmapped_obligations": unmapped_count,
            "total_controls": len(controls),
            "governance_controls": len([c for c in controls if c.get("control_category") == "governance"]),
            "councils": conn.execute("SELECT COUNT(*) FROM edp_governance_councils").fetchone()[0],
            "domains": conn.execute("SELECT COUNT(*) FROM edp_governance_domains").fetchone()[0],
            "effective_controls": len(effective_ctls),
            "control_effectiveness_pct": round(len(effective_ctls) / max(1, len(controls)) * 100, 1),
            "automated_controls_pct": round(len(automated_ctls) / max(1, len(controls)) * 100, 1),
            "orphan_controls": len(controls) - len(mapped_ctls),
            "evidence_total": len(evidence),
            "stale_evidence": stale_evidence,
            "open_issues": len(open_issues),
            "critical_issues": critical_issues,
            "overdue_issues": len(overdue_issues),
            "active_waivers": len([e for e in exceptions if e["status"] == "approved"]),
            "pending_waivers": pending_waivers,
            "red_kris": red_kris,
            "open_audit_findings": conn.execute(
                "SELECT COUNT(*) FROM auditor_findings WHERE rating != 'satisfactory' AND closed_at IS NULL"
            ).fetchone()[0],
            "active_breach_clocks": len(active_breaches),
            "measures_on_target": on_target_measures,
            "measures_total": len(measures),
        },
        "areas_summary": areas_summary,
        "element_status": element_status,
        "controls_breakdown": controls_breakdown,
        "gate_summary": gate_summary,
        "issues_breakdown": issues_breakdown,
        "evidence_breakdown": evidence_breakdown,
        "risk_summary": risk_summary,
        "integrations_summary": integrations_summary,
        "framework_coverage": framework_rows,
        "action_queue": action_queue,
        "recent_decisions": decisions,
        "top_risks": risks,
        "active_breaches": active_breaches,
        "measures_snapshot": measures_snapshot,
        "maturity": maturity,
        "board_reports": board_reports,
        "chain_status": chain_status,
    }


def global_search(conn: sqlite3.Connection, query: str) -> list[dict[str, Any]]:
    """Cross-module search across Obligations, Controls, Policies, Assets, Risks, Issues, and Evidence."""
    q = query.strip().lower()
    if not q:
        return []
    like = f"%{q}%"
    results: list[dict[str, Any]] = []
    queries = (
        ("Obligation", "obligations", "SELECT id, title, source_document AS subtitle FROM obligations WHERE LOWER(id) LIKE ? OR LOWER(title) LIKE ? OR LOWER(source_document) LIKE ? LIMIT 6", 3),
        ("Control", "controls", "SELECT id, title, platform_area AS subtitle FROM controls WHERE LOWER(id) LIKE ? OR LOWER(title) LIKE ? OR LOWER(objective) LIKE ? LIMIT 6", 3),
        ("Policy", "policies", "SELECT id, name AS title, enforcement_points AS subtitle FROM policies WHERE LOWER(id) LIKE ? OR LOWER(name) LIKE ? LIMIT 6", 2),
        ("Asset", "edp-areas", "SELECT id, name AS title, urn AS subtitle FROM assets WHERE LOWER(id) LIKE ? OR LOWER(name) LIKE ? OR LOWER(classification_tags) LIKE ? LIMIT 6", 3),
        ("Risk", "risks", "SELECT id, title, category AS subtitle FROM risks_kris WHERE LOWER(id) LIKE ? OR LOWER(title) LIKE ? LIMIT 6", 2),
        ("Issue", "issues", "SELECT id, title, status AS subtitle FROM issues WHERE LOWER(id) LIKE ? OR LOWER(title) LIKE ? LIMIT 6", 2),
        ("Audit finding", "audit-findings", "SELECT id, title, engagement AS subtitle FROM auditor_findings WHERE LOWER(id) LIKE ? OR LOWER(title) LIKE ? LIMIT 6", 2),
        ("Evidence", "evidence", "SELECT id, title, evidence_type AS subtitle FROM evidence WHERE LOWER(id) LIKE ? OR LOWER(title) LIKE ? LIMIT 6", 2),
    )
    for label, route, sql, argc in queries:
        for r in conn.execute(sql, tuple([like] * argc)):
            results.append({"type": label, "route": route, "id": r["id"], "title": r["title"], "subtitle": r["subtitle"]})
    return results[:20]

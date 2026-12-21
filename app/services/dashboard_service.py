"""M12 Executive Posture Aggregation & Cross-Entity Global Search Service."""

from __future__ import annotations

import sqlite3
from typing import Any

from app.db.audit_log import verify_audit_chain
from app.db.connection import rows_to_list
from app.services.policy_service import expire_stale_waivers


def build_dashboard_payload(conn: sqlite3.Connection) -> dict[str, Any]:
    """Compute real-time executive compliance posture across all 15 modules and 10 EDP areas."""
    expire_stale_waivers(conn)
    conn.commit()

    obligations = rows_to_list(conn.execute("SELECT * FROM obligations").fetchall())
    controls = rows_to_list(conn.execute("SELECT * FROM controls").fetchall())
    maps = rows_to_list(conn.execute("SELECT * FROM control_obligation_map").fetchall())
    evidence = rows_to_list(conn.execute("SELECT * FROM evidence").fetchall())
    exceptions = rows_to_list(conn.execute("SELECT * FROM exceptions").fetchall())
    issues = rows_to_list(conn.execute("SELECT * FROM issues").fetchall())
    risks = rows_to_list(conn.execute("SELECT * FROM risks_kris").fetchall())
    incidents = rows_to_list(conn.execute("SELECT * FROM incidents").fetchall())
    measures = rows_to_list(conn.execute("SELECT * FROM measures").fetchall())
    elements = rows_to_list(conn.execute("SELECT * FROM edp_area_elements").fetchall())
    decisions = rows_to_list(conn.execute("SELECT * FROM gate_decisions ORDER BY timestamp DESC LIMIT 12").fetchall())
    board_reports = rows_to_list(conn.execute("SELECT * FROM board_reports ORDER BY generated_at DESC").fetchall())
    maturity = rows_to_list(conn.execute("SELECT * FROM maturity_assessments ORDER BY area_code ASC").fetchall())

    mapped_obls = {m["obligation_id"] for m in maps}
    mapped_ctls = {m["control_id"] for m in maps}
    effective_ctls = [c for c in controls if c["effectiveness"] == "effective"]
    automated_ctls = [c for c in controls if c["automation_level"] == "automated"]
    open_issues = [i for i in issues if i["status"] != "closed"]
    active_breaches = [i for i in incidents if i["personal_data_breach"] == 1 and i["status"] != "closed"]

    area_map: dict[str, dict[str, Any]] = {}
    for el in elements:
        code = el["area_code"]
        bucket = area_map.setdefault(
            code,
            {"area_code": code, "area_name": el["area_name"], "scores": [], "compliant": 0, "attention": 0, "non_compliant": 0, "element_count": 0},
        )
        bucket["scores"].append(el["score"])
        bucket[el["status"]] += 1
        bucket["element_count"] += 1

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

    obl_by_type: dict[str, dict[str, int]] = {}
    for o in obligations:
        stat = obl_by_type.setdefault(o["obligation_type"], {"total": 0, "mapped": 0})
        stat["total"] += 1
        if o["id"] in mapped_obls:
            stat["mapped"] += 1

    return {
        "posture_score": round(sum(a["score"] for a in areas_summary) / max(1, len(areas_summary)), 1),
        "kpis": {
            "total_obligations": len(obligations),
            "obligation_coverage_pct": round(len(mapped_obls) / max(1, len(obligations)) * 100, 1),
            "unmapped_obligations": len(obligations) - len(mapped_obls),
            "total_controls": len(controls),
            "effective_controls": len(effective_ctls),
            "control_effectiveness_pct": round(len(effective_ctls) / max(1, len(controls)) * 100, 1),
            "automated_controls_pct": round(len(automated_ctls) / max(1, len(controls)) * 100, 1),
            "orphan_controls": len(controls) - len(mapped_ctls),
            "evidence_total": len(evidence),
            "stale_evidence": len([e for e in evidence if e["status"] == "stale"]),
            "open_issues": len(open_issues),
            "critical_issues": len([i for i in open_issues if i["severity"] == "critical"]),
            "active_waivers": len([e for e in exceptions if e["status"] == "approved"]),
            "pending_waivers": len([e for e in exceptions if e["status"] == "pending"]),
            "red_kris": len([r for r in risks if r["kri_status"] == "red"]),
            "active_breach_clocks": len(active_breaches),
        },
        "areas_summary": areas_summary,
        "obligations_by_type": obl_by_type,
        "recent_decisions": decisions,
        "top_risks": risks,
        "active_breaches": active_breaches,
        "measures_snapshot": measures[:6],
        "maturity": maturity,
        "board_reports": board_reports,
        "chain_status": verify_audit_chain(conn),
    }


def global_search(conn: sqlite3.Connection, query: str) -> list[dict[str, Any]]:
    """Cross-module search across Obligations, Controls, Policies, Assets, Issues, and Evidence."""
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
        ("Issue", "issues", "SELECT id, title, status AS subtitle FROM issues WHERE LOWER(id) LIKE ? OR LOWER(title) LIKE ? LIMIT 6", 2),
        ("Evidence", "evidence", "SELECT id, title, evidence_type AS subtitle FROM evidence WHERE LOWER(id) LIKE ? OR LOWER(title) LIKE ? LIMIT 6", 2),
    )
    for label, route, sql, argc in queries:
        for r in conn.execute(sql, tuple([like] * argc)):
            results.append({"type": label, "route": route, "id": r["id"], "title": r["title"], "subtitle": r["subtitle"]})
    return results[:20]

"""EDP Data Governance & Governance Controls Routes (ISO/IEC 38505-1, DAMA-DMBOK, NIST CSF 2.0 GV)."""

from __future__ import annotations

import json
from typing import Any

from app.api.router import JsonResponse, RequestContext, Router
from app.core.crypto import new_id, utc_now_iso
from app.core.errors import NotFoundError, ValidationError
from app.core.rbac import require_management_write
from app.db.audit_log import append_audit_log
from app.db.connection import row_to_dict, rows_to_list
from app.seed.edp_governance_seed import GOVERNANCE_PILLARS

_VALID_CERT = {"certified", "provisional", "at_risk"}
_VALID_DECISION_STATUS = {"approved", "in_review", "deferred"}


def _parse_json_list(raw: str | None) -> list[str]:
    try:
        val = json.loads(raw or "[]")
        return [str(x) for x in val] if isinstance(val, list) else []
    except json.JSONDecodeError:
        return []


def _hydrate_edp_governance(conn: Any) -> dict[str, Any]:
    gov_controls = rows_to_list(
        conn.execute(
            "SELECT * FROM controls WHERE control_category = 'governance' ORDER BY id"
        ).fetchall()
    )
    for ctl in gov_controls:
        mapped = rows_to_list(
            conn.execute(
                """SELECT o.id, o.id AS obligation_id, o.title, o.title AS obligation_title,
                          o.obligation_type, o.status, m.coverage
                   FROM control_obligation_map m JOIN obligations o ON o.id = m.obligation_id
                   WHERE m.control_id = ?""",
                (ctl["id"],),
            ).fetchall()
        )
        ctl["mapped_obligations"] = mapped
        ctl["obligations"] = mapped
        ctl["framework_refs"] = rows_to_list(
            conn.execute("SELECT * FROM framework_refs WHERE control_id = ?", (ctl["id"],)).fetchall()
        )
        ctl["evidence_count"] = conn.execute(
            "SELECT COUNT(*) AS c FROM evidence WHERE control_id = ?", (ctl["id"],)
        ).fetchone()["c"]
        ctl["policies"] = rows_to_list(
            conn.execute(
                "SELECT id, name, rule_language, status, severity FROM policies WHERE control_id = ?",
                (ctl["id"],),
            ).fetchall()
        )

    councils = rows_to_list(
        conn.execute("SELECT * FROM edp_governance_councils ORDER BY code").fetchall()
    )
    decisions = rows_to_list(
        conn.execute(
            """SELECT d.*, c.code AS council_code, c.name AS council_name
               FROM edp_governance_decisions d
               JOIN edp_governance_councils c ON c.id = d.council_id
               ORDER BY d.effective_date DESC, d.id DESC"""
        ).fetchall()
    )
    dec_counts: dict[str, int] = {}
    for d in decisions:
        dec_counts[d["council_id"]] = dec_counts.get(d["council_id"], 0) + 1
    for c in councils:
        c["members"] = _parse_json_list(c.get("members_json"))
        c["decisions_count"] = dec_counts.get(c["id"], 0)

    domains = rows_to_list(
        conn.execute("SELECT * FROM edp_governance_domains ORDER BY id").fetchall()
    )
    assets = rows_to_list(conn.execute("SELECT * FROM assets").fetchall())
    assets_by_domain: dict[str, list[dict[str, Any]]] = {}
    for a in assets:
        assets_by_domain.setdefault(a["domain"], []).append(a)

    for dom in domains:
        d_assets = assets_by_domain.get(dom["domain_name"], [])
        dom["asset_count"] = len(d_assets)
        dom["registered_assets"] = sum(1 for a in d_assets if a["registered"])
        dom["unassigned_assets"] = sum(
            1 for a in d_assets if not a["owner"] or a["owner"].lower() == "unassigned"
        )
        scores = [float(a["dq_score"]) for a in d_assets if a["dq_score"] is not None]
        dom["avg_dq_score"] = round(sum(scores) / len(scores), 1) if scores else None

    all_obligations = rows_to_list(
        conn.execute("SELECT id, title, obligation_type FROM obligations ORDER BY id").fetchall()
    )

    total_gov = len(gov_controls)
    effective_gov = sum(1 for c in gov_controls if c["effectiveness"] == "effective")
    automated_gov = sum(1 for c in gov_controls if c["automation_level"] in ("automated", "semi-automated"))
    pillars_covered = sorted({c["governance_pillar"] for c in gov_controls if c.get("governance_pillar")})
    certified_domains = sum(1 for d in domains if d["certification_status"] == "certified")
    at_risk_domains = sum(1 for d in domains if d["certification_status"] == "at_risk")
    unassigned_total = sum(
        1 for a in assets if not a["owner"] or a["owner"].lower() == "unassigned"
    )

    return {
        "summary": {
            "governance_controls_total": total_gov,
            "governance_controls_effective": effective_gov,
            "governance_controls_effective_pct": round((effective_gov / total_gov) * 100.0, 1) if total_gov else 0.0,
            "governance_controls_automated_pct": round((automated_gov / total_gov) * 100.0, 1) if total_gov else 0.0,
            "councils_total": len(councils),
            "councils_active": sum(1 for c in councils if c["status"] == "active"),
            "domains_total": len(domains),
            "domains_certified": certified_domains,
            "domains_at_risk": at_risk_domains,
            "unassigned_assets": unassigned_total,
            "decisions_total": len(decisions),
            "pillars_covered": len(pillars_covered),
            "pillars_total": len(GOVERNANCE_PILLARS),
        },
        "pillars": GOVERNANCE_PILLARS,
        "governance_controls": gov_controls,
        "councils": councils,
        "domains": domains,
        "decisions": decisions,
        "all_obligations": all_obligations,
    }


def register_edp_governance_routes(router: Router) -> None:
    @router.get("/api/edp-governance")
    def get_edp_governance(ctx: RequestContext) -> JsonResponse:
        return JsonResponse(_hydrate_edp_governance(ctx.conn))

    @router.post("/api/edp-governance/controls")
    def create_governance_control(ctx: RequestContext) -> JsonResponse:
        require_management_write(ctx.persona, ctx.conn, "CREATE_EDP_GOVERNANCE_CONTROL", "CTL-GOV-NEW")
        b = ctx.body
        title = (b.get("title") or "").strip()
        if not title:
            raise ValidationError("Governance control title is required")
        pillar = (b.get("governance_pillar") or "Evaluate").strip()
        if pillar not in GOVERNANCE_PILLARS:
            raise ValidationError(f"governance_pillar must be one of: {', '.join(GOVERNANCE_PILLARS)}")
        nature = (b.get("nature") or "preventive").strip()
        if nature not in {"preventive", "detective", "corrective", "directive"}:
            raise ValidationError("Invalid control nature")
        automation = (b.get("automation_level") or "semi-automated").strip()
        if automation not in {"automated", "semi-automated", "manual"}:
            raise ValidationError("Invalid automation_level")

        cid = (b.get("id") or "").strip() or new_id("CTL-GOV")
        now = utc_now_iso()
        ctx.conn.execute(
            """INSERT INTO controls (
                   id, title, objective, nature, automation_level, owner, frequency,
                   test_procedure, platform_area, control_category, governance_pillar,
                   status, effectiveness, version, approved_by_owner,
                   approved_by_second_line, last_tested_at, created_at, updated_at
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'governance', ?, 'pending_approval', 'not_tested', '1.0', ?, NULL, NULL, ?, ?)""",
            (
                cid,
                title,
                (b.get("objective") or title).strip(),
                nature,
                automation,
                (b.get("owner") or ctx.persona["name"]).strip(),
                (b.get("frequency") or "Quarterly").strip(),
                (b.get("test_procedure") or "Verify governance charter, approval log, and EDP area attestation.").strip(),
                (b.get("platform_area") or "A01").strip(),
                pillar,
                ctx.persona["name"] if ctx.persona["role"] == "owner" else None,
                now,
                now,
            ),
        )
        obl_ids = list(b.get("obligation_ids") or [])
        if b.get("obligation_id"):
            obl_ids.append(b["obligation_id"])
        for ob_id in obl_ids:
            ctx.conn.execute(
                """INSERT OR IGNORE INTO control_obligation_map
                   (control_id, obligation_id, coverage, rationale)
                   VALUES (?, ?, 'full', 'Mapped via EDP Governance Control Catalog')""",
                (cid, ob_id),
            )
        fw_name = (b.get("framework") or "").strip()
        fw_clause = (b.get("clause_id") or "").strip()
        if fw_name and fw_clause:
            ctx.conn.execute(
                """INSERT INTO framework_refs (control_id, framework, clause_id, title, link)
                   VALUES (?, ?, ?, ?, '')""",
                (cid, fw_name, fw_clause, title),
            )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "EDP_GOVERNANCE_CONTROL_CREATED",
            "control", cid, None, {"title": title, "governance_pillar": pillar, "platform_area": b.get("platform_area") or "A01"},
        )
        ctx.conn.commit()
        ctl = row_to_dict(ctx.conn.execute("SELECT * FROM controls WHERE id = ?", (cid,)).fetchone())
        return JsonResponse({"id": cid, "control": ctl}, status=201)

    @router.post("/api/edp-governance/councils")
    def create_council(ctx: RequestContext) -> JsonResponse:
        require_management_write(ctx.persona, ctx.conn, "CREATE_GOVERNANCE_COUNCIL", "GOV-CNC-NEW")
        b = ctx.body
        code = (b.get("code") or "").strip().upper()
        name = (b.get("name") or "").strip()
        if not code or not name:
            raise ValidationError("Council code and name are required")
        if ctx.conn.execute("SELECT 1 FROM edp_governance_councils WHERE code = ?", (code,)).fetchone():
            raise ValidationError(f"Governance council code '{code}' already exists")
        cid = new_id("GOV-CNC")
        now = utc_now_iso()
        members = b.get("members")
        if isinstance(members, str):
            members = [m.strip() for m in members.split(",") if m.strip()]
        elif not isinstance(members, list):
            members = [b.get("chair") or ctx.persona["name"]]
        ctx.conn.execute(
            """INSERT INTO edp_governance_councils (
                   id, code, name, mandate, chair, cadence, quorum_rule, edp_scope,
                   members_json, last_session_at, next_session_at, status, created_at, updated_at
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)""",
            (
                cid,
                code,
                name,
                (b.get("mandate") or "Enterprise Data Platform governance oversight and decisioning.").strip(),
                (b.get("chair") or ctx.persona["name"]).strip(),
                (b.get("cadence") or "Monthly").strip(),
                (b.get("quorum_rule") or "Chair + 2nd Line Compliance + >= 2 Domain Owners").strip(),
                (b.get("edp_scope") or "Enterprise-Wide (A01–A10)").strip(),
                json.dumps(members),
                now,
                b.get("next_session_at") or now,
                now,
                now,
            ),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "EDP_COUNCIL_CREATED",
            "edp_governance_council", cid, None, {"code": code, "name": name},
        )
        ctx.conn.commit()
        return JsonResponse({"id": cid, "code": code, "name": name}, status=201)

    @router.post("/api/edp-governance/councils/{council_id}/update")
    def update_council(ctx: RequestContext) -> JsonResponse:
        cid = ctx.params["council_id"]
        require_management_write(ctx.persona, ctx.conn, "UPDATE_GOVERNANCE_COUNCIL", cid)
        cur = row_to_dict(
            ctx.conn.execute("SELECT * FROM edp_governance_councils WHERE id = ?", (cid,)).fetchone()
        )
        if not cur:
            raise NotFoundError(f"Governance council '{cid}' not found")
        b = ctx.body
        members = b.get("members")
        if isinstance(members, str):
            members_json = json.dumps([m.strip() for m in members.split(",") if m.strip()])
        elif isinstance(members, list):
            members_json = json.dumps([str(m) for m in members if str(m).strip()])
        else:
            members_json = cur["members_json"]
        status = (b.get("status") or cur["status"]).strip()
        if status not in {"active", "inactive"}:
            raise ValidationError("status must be 'active' or 'inactive'")
        now = utc_now_iso()
        ctx.conn.execute(
            """UPDATE edp_governance_councils
               SET name = ?, mandate = ?, chair = ?, cadence = ?, quorum_rule = ?,
                   edp_scope = ?, members_json = ?, status = ?, updated_at = ?
               WHERE id = ?""",
            (
                (b.get("name") or cur["name"]).strip(),
                (b.get("mandate") if b.get("mandate") is not None else cur["mandate"]).strip(),
                (b.get("chair") or cur["chair"]).strip(),
                (b.get("cadence") or cur["cadence"]).strip(),
                (b.get("quorum_rule") or cur["quorum_rule"]).strip(),
                (b.get("edp_scope") or cur["edp_scope"]).strip(),
                members_json,
                status,
                now,
                cid,
            ),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "EDP_COUNCIL_UPDATED",
            "edp_governance_council", cid, {"chair": cur["chair"], "cadence": cur["cadence"]},
            {"chair": b.get("chair") or cur["chair"], "cadence": b.get("cadence") or cur["cadence"]},
        )
        ctx.conn.commit()
        return JsonResponse({"id": cid, "updated": True})

    @router.post("/api/edp-governance/domains/{domain_id}/update")
    def update_domain(ctx: RequestContext) -> JsonResponse:
        did = ctx.params["domain_id"]
        require_management_write(ctx.persona, ctx.conn, "UPDATE_GOVERNANCE_DOMAIN", did)
        cur = row_to_dict(
            ctx.conn.execute("SELECT * FROM edp_governance_domains WHERE id = ?", (did,)).fetchone()
        )
        if not cur:
            raise NotFoundError(f"Governance domain '{did}' not found")
        b = ctx.body
        cert = (b.get("certification_status") or cur["certification_status"]).strip()
        if cert not in _VALID_CERT:
            raise ValidationError(f"certification_status must be one of: {', '.join(sorted(_VALID_CERT))}")
        sla = int(b.get("stewardship_sla_hours") or cur["stewardship_sla_hours"])
        now = utc_now_iso()
        attested_at = now if b.get("attest_now") else cur["last_attested_at"]
        ctx.conn.execute(
            """UPDATE edp_governance_domains
               SET executive_sponsor = ?, data_owner = ?, data_steward = ?, compliance_liaison = ?,
                   edp_areas = ?, certification_status = ?, stewardship_sla_hours = ?,
                   last_attested_at = ?, notes = ?, updated_at = ?
               WHERE id = ?""",
            (
                (b.get("executive_sponsor") or cur["executive_sponsor"]).strip(),
                (b.get("data_owner") or cur["data_owner"]).strip(),
                (b.get("data_steward") or cur["data_steward"]).strip(),
                (b.get("compliance_liaison") or cur["compliance_liaison"]).strip(),
                (b.get("edp_areas") or cur["edp_areas"]).strip(),
                cert,
                sla,
                attested_at,
                (b.get("notes") if b.get("notes") is not None else cur["notes"]).strip(),
                now,
                did,
            ),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "EDP_DOMAIN_STEWARDSHIP_UPDATED",
            "edp_governance_domain", did,
            {"certification_status": cur["certification_status"], "data_owner": cur["data_owner"]},
            {"certification_status": cert, "data_owner": b.get("data_owner") or cur["data_owner"]},
        )
        ctx.conn.commit()
        return JsonResponse({"id": did, "certification_status": cert, "updated": True})

    @router.post("/api/edp-governance/decisions")
    def create_decision(ctx: RequestContext) -> JsonResponse:
        require_management_write(ctx.persona, ctx.conn, "CREATE_GOVERNANCE_DECISION", "DEC-NEW")
        b = ctx.body
        council_id = (b.get("council_id") or "").strip()
        title = (b.get("title") or "").strip()
        if not council_id or not title:
            raise ValidationError("council_id and title are required")
        if not ctx.conn.execute("SELECT 1 FROM edp_governance_councils WHERE id = ?", (council_id,)).fetchone():
            raise ValidationError(f"Governance council '{council_id}' not found")
        status = (b.get("status") or "approved").strip()
        if status not in _VALID_DECISION_STATUS:
            raise ValidationError(f"status must be one of: {', '.join(sorted(_VALID_DECISION_STATUS))}")
        dec_id = new_id("DEC")
        now = utc_now_iso()
        eff_date = (b.get("effective_date") or now[:10]).strip()
        ctx.conn.execute(
            """INSERT INTO edp_governance_decisions (
                   id, council_id, title, decision_type, edp_area, owner,
                   status, effective_date, rationale, created_at
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                dec_id,
                council_id,
                title,
                (b.get("decision_type") or "Standard Approval").strip(),
                (b.get("edp_area") or "A01").strip(),
                (b.get("owner") or ctx.persona["name"]).strip(),
                status,
                eff_date,
                (b.get("rationale") or "Approved per EDP Governance Council quorum.").strip(),
                now,
            ),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "EDP_GOVERNANCE_DECISION_RECORDED",
            "edp_governance_decision", dec_id, None, {"council_id": council_id, "title": title, "status": status},
        )
        ctx.conn.commit()
        return JsonResponse({"id": dec_id, "title": title, "status": status}, status=201)

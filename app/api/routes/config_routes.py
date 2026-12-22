"""Enterprise Compliance Framework Configuration Routes (Pillars A, B, C — 12 Domains)."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from app.api.router import JsonResponse, RequestContext, Router
from app.core.crypto import new_id, utc_now_iso
from app.core.errors import NotFoundError, ValidationError
from app.core.rbac import require_management_write
from app.db.audit_log import append_audit_log
from app.db.connection import row_to_dict, rows_to_list
from app.seed.config_seed import FRAMEWORK_TAXONOMY, seed_compliance_config

VALID_MODES = {"enforced", "advisory", "audit_only", "disabled"}


def _domain_live_metrics(conn: sqlite3.Connection) -> dict[str, dict[str, Any]]:
    """Compute live record counts from core compliance tables mapped to each of the 12 framework domains."""
    q = lambda sql: int(conn.execute(sql).fetchone()[0])
    return {
        "regulatory_requirements": {"count": q("SELECT COUNT(*) FROM obligations WHERE obligation_type='regulatory'"), "unit": "regulatory obligations"},
        "industry_standards": {"count": q("SELECT COUNT(DISTINCT framework) FROM framework_refs"), "unit": "mapped standards"},
        "contractual_obligations": {"count": q("SELECT COUNT(*) FROM contract_obligations") + q("SELECT COUNT(*) FROM obligations WHERE obligation_type='contractual'"), "unit": "contractual clauses"},
        "enterprise_policies": {"count": q("SELECT COUNT(*) FROM policies"), "unit": "policy-as-code rules"},
        "data_governance_standards": {"count": q("SELECT COUNT(*) FROM assets"), "unit": "governed assets"},
        "security_standards": {"count": q("SELECT COUNT(*) FROM controls WHERE platform_area IN ('A01','A02','A03')"), "unit": "security controls"},
        "operational_procedures": {"count": q("SELECT COUNT(*) FROM gate_decisions"), "unit": "enforced procedures"},
        "risk_assessment": {"count": q("SELECT COUNT(*) FROM risks_kris"), "unit": "tracked risks & KRIs"},
        "control_assessment": {"count": q("SELECT COUNT(*) FROM control_tests"), "unit": "control evaluations"},
        "internal_external_audits": {"count": q("SELECT COUNT(*) FROM auditor_findings"), "unit": "audit findings"},
        "evidence_management": {"count": q("SELECT COUNT(*) FROM evidence"), "unit": "WORM evidence artifacts"},
        "remediation_monitoring": {"count": q("SELECT COUNT(*) FROM issues WHERE status!='closed'") + q("SELECT COUNT(*) FROM measures"), "unit": "active measures & issues"},
    }


def _hydrate_item(row: dict[str, Any]) -> dict[str, Any]:
    item = dict(row)
    try:
        item["settings"] = json.loads(item.get("settings_json") or "{}")
    except json.JSONDecodeError:
        item["settings"] = {}
    item["enabled"] = bool(item.get("enabled", 1))
    return item


def _build_config_payload(conn: sqlite3.Connection) -> dict[str, Any]:
    seed_compliance_config(conn, utc_now_iso())
    raw_items = rows_to_list(
        conn.execute(
            "SELECT * FROM compliance_framework_config ORDER BY pillar_code ASC, domain_key ASC, id ASC"
        ).fetchall()
    )
    items = [_hydrate_item(r) for r in raw_items]
    live_metrics = _domain_live_metrics(conn)

    by_domain: dict[str, list[dict[str, Any]]] = {}
    for it in items:
        by_domain.setdefault(it["domain_key"], []).append(it)

    pillars: list[dict[str, Any]] = []
    for p_meta in FRAMEWORK_TAXONOMY:
        p_code = p_meta["code"]
        domains_out: list[dict[str, Any]] = []
        p_total = 0
        p_enabled = 0
        p_enforced = 0
        for d_meta in p_meta["domains"]:
            d_items = by_domain.get(d_meta["key"], [])
            d_enabled = sum(1 for x in d_items if x["enabled"])
            d_enforced = sum(1 for x in d_items if x["enabled"] and x["enforcement_mode"] == "enforced")
            p_total += len(d_items)
            p_enabled += d_enabled
            p_enforced += d_enforced
            domains_out.append({
                "key": d_meta["key"],
                "name": d_meta["name"],
                "linked_route": d_meta["linked_route"],
                "live_metric": live_metrics.get(d_meta["key"], {"count": 0, "unit": "items"}),
                "total": len(d_items),
                "enabled": d_enabled,
                "enforced": d_enforced,
                "items": d_items,
            })
        pillars.append({
            "code": p_code,
            "name": p_meta["name"],
            "subtitle": p_meta["subtitle"],
            "total": p_total,
            "enabled": p_enabled,
            "enforced": p_enforced,
            "readiness_pct": round((p_enabled / max(1, p_total)) * 100, 1),
            "domains": domains_out,
        })

    total_items = len(items)
    enabled_items = sum(1 for x in items if x["enabled"])
    enforced_items = sum(1 for x in items if x["enabled"] and x["enforcement_mode"] == "enforced")
    advisory_items = sum(1 for x in items if x["enabled"] and x["enforcement_mode"] == "advisory")
    audit_only_items = sum(1 for x in items if x["enabled"] and x["enforcement_mode"] == "audit_only")

    return {
        "summary": {
            "total_items": total_items,
            "enabled_items": enabled_items,
            "disabled_items": total_items - enabled_items,
            "enforced_items": enforced_items,
            "advisory_items": advisory_items,
            "audit_only_items": audit_only_items,
            "readiness_pct": round((enabled_items / max(1, total_items)) * 100, 1),
            "domain_count": sum(len(p["domains"]) for p in pillars),
            "pillar_count": len(pillars),
        },
        "pillars": pillars,
        "items": items,
    }


def register_config_routes(router: Router) -> None:
    @router.get("/api/compliance-config")
    def get_compliance_config(ctx: RequestContext) -> JsonResponse:
        return JsonResponse(_build_config_payload(ctx.conn))

    @router.post("/api/compliance-config")
    def create_config_item(ctx: RequestContext) -> JsonResponse:
        require_management_write(ctx.persona, ctx.conn, "CREATE_COMPLIANCE_CONFIG", "CFG")
        b = ctx.body
        name = (b.get("name") or "").strip()
        pillar_code = (b.get("pillar_code") or "").strip().upper()
        domain_key = (b.get("domain_key") or "").strip()
        if not name:
            raise ValidationError("Configuration item name is required")

        pillar_meta = next((p for p in FRAMEWORK_TAXONOMY if p["code"] == pillar_code), None)
        if not pillar_meta:
            raise ValidationError("pillar_code must be one of A, B, or C")
        domain_meta = next((d for d in pillar_meta["domains"] if d["key"] == domain_key), None)
        if not domain_meta:
            raise ValidationError(f"domain_key '{domain_key}' is not valid for Pillar {pillar_code}")

        mode = (b.get("enforcement_mode") or "enforced").strip().lower()
        if mode not in VALID_MODES:
            raise ValidationError(f"enforcement_mode must be one of {sorted(VALID_MODES)}")

        enabled = 0 if mode == "disabled" else (1 if b.get("enabled", True) else 0)
        settings = b.get("settings") if isinstance(b.get("settings"), dict) else {}
        cid = new_id(f"CFG-{pillar_code}")
        item_code = (b.get("item_code") or cid).strip().upper()
        now = utc_now_iso()

        ctx.conn.execute(
            """INSERT INTO compliance_framework_config (
                   id, pillar_code, pillar_name, domain_key, domain_name, item_code,
                   name, description, enabled, enforcement_mode, scope, owner,
                   review_cadence, settings_json, linked_route, updated_by, updated_at
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                cid,
                pillar_code,
                pillar_meta["name"],
                domain_key,
                domain_meta["name"],
                item_code,
                name,
                (b.get("description") or "Enterprise compliance framework requirement.").strip(),
                enabled,
                mode,
                (b.get("scope") or "Enterprise-Wide").strip(),
                (b.get("owner") or ctx.persona["name"]).strip(),
                (b.get("review_cadence") or "Quarterly").strip(),
                json.dumps(settings),
                domain_meta["linked_route"],
                ctx.persona["name"],
                now,
            ),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "COMPLIANCE_CONFIG_CREATED",
            "compliance_config", cid, None,
            {"pillar": pillar_code, "domain": domain_key, "name": name, "enforcement_mode": mode},
        )
        ctx.conn.commit()
        created = _hydrate_item(row_to_dict(ctx.conn.execute("SELECT * FROM compliance_framework_config WHERE id = ?", (cid,)).fetchone()))
        return JsonResponse({"id": cid, "item": created}, status=201)

    @router.post("/api/compliance-config/{item_id}/toggle")
    def toggle_config_item(ctx: RequestContext) -> JsonResponse:
        item_id = ctx.params["item_id"]
        require_management_write(ctx.persona, ctx.conn, "TOGGLE_COMPLIANCE_CONFIG", item_id)
        existing = row_to_dict(ctx.conn.execute("SELECT * FROM compliance_framework_config WHERE id = ?", (item_id,)).fetchone())
        if not existing:
            raise NotFoundError(f"Configuration item '{item_id}' not found")

        new_enabled = 0 if existing["enabled"] else 1
        new_mode = existing["enforcement_mode"]
        if new_enabled == 0:
            new_mode = "disabled"
        elif new_mode == "disabled":
            new_mode = "enforced"

        now = utc_now_iso()
        ctx.conn.execute(
            "UPDATE compliance_framework_config SET enabled = ?, enforcement_mode = ?, updated_by = ?, updated_at = ? WHERE id = ?",
            (new_enabled, new_mode, ctx.persona["name"], now, item_id),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "COMPLIANCE_CONFIG_TOGGLED",
            "compliance_config", item_id,
            {"enabled": bool(existing["enabled"]), "enforcement_mode": existing["enforcement_mode"]},
            {"enabled": bool(new_enabled), "enforcement_mode": new_mode},
        )
        ctx.conn.commit()
        updated = _hydrate_item(row_to_dict(ctx.conn.execute("SELECT * FROM compliance_framework_config WHERE id = ?", (item_id,)).fetchone()))
        return JsonResponse({"id": item_id, "item": updated})

    @router.post("/api/compliance-config/{item_id}/update")
    def update_config_item(ctx: RequestContext) -> JsonResponse:
        item_id = ctx.params["item_id"]
        require_management_write(ctx.persona, ctx.conn, "UPDATE_COMPLIANCE_CONFIG", item_id)
        existing = row_to_dict(ctx.conn.execute("SELECT * FROM compliance_framework_config WHERE id = ?", (item_id,)).fetchone())
        if not existing:
            raise NotFoundError(f"Configuration item '{item_id}' not found")

        b = ctx.body
        mode = (b.get("enforcement_mode") or existing["enforcement_mode"]).strip().lower()
        if mode not in VALID_MODES:
            raise ValidationError(f"enforcement_mode must be one of {sorted(VALID_MODES)}")

        if "enabled" in b:
            enabled = 1 if bool(b["enabled"]) else 0
            if enabled == 0:
                mode = "disabled"
            elif mode == "disabled":
                mode = "enforced"
        else:
            enabled = 0 if mode == "disabled" else 1

        settings = b.get("settings")
        if settings is None:
            settings_json = existing["settings_json"]
        elif isinstance(settings, dict):
            settings_json = json.dumps(settings)
        else:
            raise ValidationError("settings must be a JSON object")

        name = (b.get("name") or existing["name"]).strip()
        description = (b.get("description") if b.get("description") is not None else existing["description"]).strip()
        scope = (b.get("scope") or existing["scope"]).strip()
        owner = (b.get("owner") or existing["owner"]).strip()
        review_cadence = (b.get("review_cadence") or existing["review_cadence"]).strip()
        now = utc_now_iso()

        ctx.conn.execute(
            """UPDATE compliance_framework_config
               SET name = ?, description = ?, enabled = ?, enforcement_mode = ?,
                   scope = ?, owner = ?, review_cadence = ?, settings_json = ?,
                   updated_by = ?, updated_at = ?
               WHERE id = ?""",
            (name, description, enabled, mode, scope, owner, review_cadence, settings_json, ctx.persona["name"], now, item_id),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "COMPLIANCE_CONFIG_UPDATED",
            "compliance_config", item_id,
            {"enforcement_mode": existing["enforcement_mode"], "scope": existing["scope"], "owner": existing["owner"]},
            {"enforcement_mode": mode, "enabled": bool(enabled), "scope": scope, "owner": owner},
        )
        ctx.conn.commit()
        updated = _hydrate_item(row_to_dict(ctx.conn.execute("SELECT * FROM compliance_framework_config WHERE id = ?", (item_id,)).fetchone()))
        return JsonResponse({"id": item_id, "item": updated})

    @router.post("/api/compliance-config/pillar/{pillar_code}/mode")
    def bulk_update_pillar_mode(ctx: RequestContext) -> JsonResponse:
        pillar_code = ctx.params["pillar_code"].strip().upper()
        require_management_write(ctx.persona, ctx.conn, "BULK_UPDATE_PILLAR_CONFIG", f"PILLAR-{pillar_code}")
        if pillar_code not in {"A", "B", "C"}:
            raise ValidationError("pillar_code must be A, B, or C")
        mode = (ctx.body.get("enforcement_mode") or "").strip().lower()
        if mode not in VALID_MODES:
            raise ValidationError(f"enforcement_mode must be one of {sorted(VALID_MODES)}")

        enabled = 0 if mode == "disabled" else 1
        now = utc_now_iso()
        cur = ctx.conn.execute(
            """UPDATE compliance_framework_config
               SET enabled = ?, enforcement_mode = ?, updated_by = ?, updated_at = ?
               WHERE pillar_code = ?""",
            (enabled, mode, ctx.persona["name"], now, pillar_code),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "PILLAR_CONFIG_BULK_UPDATED",
            "compliance_config", f"PILLAR-{pillar_code}", None,
            {"pillar_code": pillar_code, "enforcement_mode": mode, "updated_count": cur.rowcount},
        )
        ctx.conn.commit()
        return JsonResponse({"pillar_code": pillar_code, "enforcement_mode": mode, "updated_count": cur.rowcount})

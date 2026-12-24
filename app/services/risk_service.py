"""M10 Risk Register: ratings, KRIs, reviews, acceptance and history."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from app.core.crypto import new_id, utc_now_iso, utc_today_str
from app.core.errors import AuthorityMatrixError, ConflictError, NotFoundError, SegregationOfDutiesError, ValidationError
from app.db.audit_log import append_audit_log
from app.db.connection import row_to_dict, rows_to_list

FALLBACK_APPETITE = 10
RATINGS = ("inherent_likelihood", "inherent_impact", "residual_likelihood", "residual_impact")
KRI_NUMBERS = ("kri_current", "kri_green_max", "kri_yellow_max")
EDITABLE_TEXT = ("title", "description", "category", "platform_area", "owner", "treatment", "preplanned_action", "kri_name", "kri_unit")
AUDITED = ("title", "owner", "residual_score", "appetite_threshold", "treatment", "kri_current", "kri_status", "next_review_date", "status")


def default_appetite(conn: sqlite3.Connection) -> int:
    """The highest acceptable score for a new risk, as set under Compliance Config."""
    row = conn.execute("SELECT settings_json FROM compliance_framework_config WHERE item_code = 'ASM-RISK'").fetchone()
    try:
        value = int(json.loads(row["settings_json"])["default_appetite_max"]) if row else FALLBACK_APPETITE
    except (KeyError, TypeError, ValueError):
        return FALLBACK_APPETITE
    return value if 1 <= value <= 25 else FALLBACK_APPETITE


def kri_status(current: float, green: float, amber: float) -> str:
    """Rate a reading. Lower readings are better unless the green limit is above the amber limit."""
    if green <= amber:
        return "green" if current <= green else "yellow" if current <= amber else "red"
    return "green" if current >= green else "yellow" if current >= amber else "red"


def list_risks(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    today = utc_today_str()
    risks = rows_to_list(conn.execute(
        "SELECT * FROM risks_kris ORDER BY status = 'closed', residual_score - appetite_threshold DESC, residual_score DESC, id"
    ).fetchall())
    for r in risks:
        r["control_ids"] = [c.strip() for c in r.pop("linked_controls").split(",") if c.strip()]
        r["over_appetite"] = r["residual_score"] > r["appetite_threshold"]
        r["review_overdue"] = bool(r["status"] == "open" and r["next_review_date"] and r["next_review_date"] < today)
    return risks


def risk_history(conn: sqlite3.Connection, risk_id: str) -> list[dict[str, Any]]:
    _load(conn, risk_id)
    return rows_to_list(conn.execute("SELECT * FROM risk_history WHERE risk_id = ? ORDER BY id DESC", (risk_id,)).fetchall())


def _load(conn: sqlite3.Connection, risk_id: str) -> dict[str, Any]:
    risk = row_to_dict(conn.execute("SELECT * FROM risks_kris WHERE id = ?", (risk_id,)).fetchone())
    if not risk:
        raise NotFoundError(f"Risk '{risk_id}' not found")
    return risk


def _load_open(conn: sqlite3.Connection, risk_id: str) -> dict[str, Any]:
    risk = _load(conn, risk_id)
    if risk["status"] != "open":
        raise ConflictError("This risk is closed. Reopen it first.")
    return risk


def _text(body: dict[str, Any], field: str, message: str) -> str:
    value = (body.get(field) or "").strip()
    if not value:
        raise ValidationError(message)
    return value


def _apply_text(risk: dict[str, Any], body: dict[str, Any]) -> None:
    for field in EDITABLE_TEXT:
        if field in body:
            risk[field] = (body[field] or "").strip()
    for field, label in (("title", "Title"), ("category", "Category"), ("owner", "Owner"), ("preplanned_action", "Response plan")):
        if not risk[field]:
            raise ValidationError(f"{label} is required")
    risk["platform_area"] = risk["platform_area"] or None
    risk["treatment"] = risk["treatment"].lower()


def _apply_controls(conn: sqlite3.Connection, risk: dict[str, Any], body: dict[str, Any]) -> None:
    if "control_ids" not in body:
        return
    ids = list(dict.fromkeys(body["control_ids"] or []))
    known = {r["id"] for r in conn.execute("SELECT id FROM controls").fetchall()}
    unknown = [c for c in ids if c not in known]
    if unknown:
        raise ValidationError(f"Control not found: {', '.join(unknown)}")
    risk["linked_controls"] = ", ".join(ids)


def _apply_ratings(risk: dict[str, Any], body: dict[str, Any]) -> None:
    for field in RATINGS:
        if body.get(field) not in (None, ""):
            risk[field] = int(body[field])
    for kind in ("inherent", "residual"):
        likelihood, impact = risk[f"{kind}_likelihood"], risk[f"{kind}_impact"]
        if likelihood and impact:
            risk[f"{kind}_score"] = likelihood * impact
    if risk["residual_score"] > risk["inherent_score"]:
        raise ValidationError("The score with controls cannot be higher than the score without controls")


def _apply_kri(risk: dict[str, Any], body: dict[str, Any]) -> None:
    for field in KRI_NUMBERS:
        if field in body:
            risk[field] = None if body[field] in (None, "") else float(body[field])
    if not risk["kri_name"]:
        risk.update(kri_name=None, kri_unit="", kri_status=None, **dict.fromkeys(KRI_NUMBERS))
        return
    if any(risk[field] is None for field in KRI_NUMBERS):
        raise ValidationError("A risk indicator needs a current reading, a green limit and an amber limit")
    risk["kri_status"] = kri_status(*(risk[field] for field in KRI_NUMBERS))


def _apply_review_date(risk: dict[str, Any], body: dict[str, Any]) -> None:
    date = (body.get("next_review_date") or risk["next_review_date"] or "")[:10]
    if not date:
        raise ValidationError("Next review date is required")
    if date != risk["next_review_date"] and date < utc_today_str():
        raise ValidationError("Next review date cannot be in the past")
    risk["next_review_date"] = date


def _check_authority(persona: dict[str, Any], before: dict[str, Any] | None, risk: dict[str, Any], standard: int) -> None:
    """Second line or executive may raise appetite; only an executive may accept a risk above it."""
    executive = persona["can_approve_high_risk_exception"]
    current_limit = before["appetite_threshold"] if before else standard
    if risk["appetite_threshold"] > current_limit and not (executive or persona["can_approve_second_line"]):
        raise AuthorityMatrixError(f"Only Compliance, the DPO or an executive can raise the appetite above {current_limit}")
    excess = risk["residual_score"] - risk["appetite_threshold"]
    accepted_excess = before["residual_score"] - before["appetite_threshold"] if before and before["treatment"] == "accept" else 0
    if risk["treatment"] == "accept" and excess > max(accepted_excess, 0) and not executive:
        raise AuthorityMatrixError("Only an executive can accept a risk that is above appetite")


def _record(
    conn: sqlite3.Connection, persona: dict[str, Any], event: str, before: dict[str, Any] | None, risk: dict[str, Any], note: str
) -> None:
    """Store the risk, its history line and its audit entry, then commit them together."""
    risk["updated_at"] = utc_now_iso()
    cols = list(risk)
    if before is None:
        conn.execute(f"INSERT INTO risks_kris ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})", list(risk.values()))
    else:
        conn.execute(f"UPDATE risks_kris SET {', '.join(f'{c} = ?' for c in cols)} WHERE id = ?", [*risk.values(), risk["id"]])
    conn.execute(
        """INSERT INTO risk_history (risk_id, recorded_at, actor, event, residual_score, appetite_threshold,
           kri_current, kri_status, note) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (risk["id"], risk["updated_at"], persona["name"], event, risk["residual_score"], risk["appetite_threshold"],
         risk["kri_current"], risk["kri_status"], note),
    )
    changed = [f for f in risk if f != "updated_at" and (before is None or before[f] != risk[f])]
    append_audit_log(
        conn, persona["name"], persona["role"], f"RISK_{event.upper()}", "risk", risk["id"],
        {f: before[f] for f in changed} if before else None,
        {**{f: risk[f] for f in (changed if before else AUDITED)}, **({"note": note} if note else {})},
    )
    conn.commit()


def create_risk(conn: sqlite3.Connection, persona: dict[str, Any], body: dict[str, Any]) -> str:
    conn.execute("BEGIN IMMEDIATE")
    if any(body.get(f) in (None, "") for f in RATINGS):
        raise ValidationError("Rate likelihood and impact, both without and with controls")
    standard = default_appetite(conn)
    risk: dict[str, Any] = {
        "id": new_id("RSK"), **dict.fromkeys(EDITABLE_TEXT, ""), "treatment": "mitigate", **dict.fromkeys(RATINGS),
        "inherent_score": 0, "residual_score": 0, "appetite_threshold": int(body.get("appetite_threshold") or standard),
        "linked_controls": "", **dict.fromkeys(KRI_NUMBERS), "kri_status": None, "next_review_date": None,
        "last_reviewed_at": None, "status": "open", "closure_reason": None,
    }
    _apply_text(risk, body)
    _apply_controls(conn, risk, body)
    _apply_ratings(risk, body)
    _apply_kri(risk, body)
    _apply_review_date(risk, body)
    _check_authority(persona, None, risk, standard)
    _record(conn, persona, "added", None, risk, "")
    return risk["id"]


def update_risk(conn: sqlite3.Connection, persona: dict[str, Any], risk_id: str, body: dict[str, Any]) -> None:
    conn.execute("BEGIN IMMEDIATE")
    before = _load_open(conn, risk_id)
    risk = dict(before)
    if body.get("appetite_threshold") not in (None, ""):
        risk["appetite_threshold"] = int(body["appetite_threshold"])
    _apply_text(risk, body)
    _apply_controls(conn, risk, body)
    _apply_ratings(risk, body)
    _apply_kri(risk, body)
    _apply_review_date(risk, body)
    _check_authority(persona, before, risk, default_appetite(conn))
    if risk == before:
        raise ValidationError("Nothing was changed")
    _record(conn, persona, "changed", before, risk, "")


def review_risk(conn: sqlite3.Connection, persona: dict[str, Any], risk_id: str, body: dict[str, Any]) -> None:
    """Record a periodic review: the current rating, the latest reading and what was found."""
    conn.execute("BEGIN IMMEDIATE")
    before = _load_open(conn, risk_id)
    note = _text(body, "note", "Describe what you found in this review")
    if any(body.get(f) in (None, "") for f in ("residual_likelihood", "residual_impact")):
        raise ValidationError("Rate the current likelihood and impact")
    if not body.get("next_review_date"):
        raise ValidationError("Next review date is required")
    if body["next_review_date"][:10] < utc_today_str():
        raise ValidationError("Next review date cannot be in the past")
    risk = dict(before)
    _apply_ratings(risk, {f: body[f] for f in ("residual_likelihood", "residual_impact")})
    _apply_kri(risk, {"kri_current": body["kri_current"]} if "kri_current" in body else {})
    _apply_review_date(risk, body)
    risk["last_reviewed_at"] = utc_now_iso()
    _check_authority(persona, before, risk, default_appetite(conn))
    _record(conn, persona, "reviewed", before, risk, note)


def close_risk(conn: sqlite3.Connection, persona: dict[str, Any], risk_id: str, body: dict[str, Any]) -> None:
    conn.execute("BEGIN IMMEDIATE")
    before = _load_open(conn, risk_id)
    reason = _text(body, "reason", "Give a reason for closing this risk")
    if before["owner"] == persona["name"]:
        raise SegregationOfDutiesError("The owner of a risk cannot close it. Ask someone else to confirm and close it.")
    _record(conn, persona, "closed", before, {**before, "status": "closed", "closure_reason": reason}, reason)


def reopen_risk(conn: sqlite3.Connection, persona: dict[str, Any], risk_id: str, body: dict[str, Any]) -> None:
    conn.execute("BEGIN IMMEDIATE")
    before = _load(conn, risk_id)
    if before["status"] != "closed":
        raise ConflictError("This risk is already open")
    reason = _text(body, "reason", "Give a reason for reopening this risk")
    _record(conn, persona, "reopened", before, {**before, "status": "open", "closure_reason": None}, reason)

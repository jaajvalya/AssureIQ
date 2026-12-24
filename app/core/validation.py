"""Shared type, range & date validation for JSON request bodies.

Fields are validated by name so every endpoint applies the same rule to the same field. Any field
not listed below must be a string. Allowed-value lists (severity, status, ...) stay in the database
schema and are translated by app.db.integrity.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from app.core.errors import ValidationError

DATE_FIELDS = frozenset({
    "due_date", "effective_date", "ends_on", "expiry_date", "next_review_date", "next_session_at", "starts_on",
})

INTEGER_FIELDS: dict[str, tuple[int, int]] = {
    "affected_records_est": (0, 10**12),
    "appetite_threshold": (1, 25),
    "current_tier": (0, 4),
    "inherent_impact": (1, 5),
    "inherent_likelihood": (1, 5),
    "residual_impact": (1, 5),
    "residual_likelihood": (1, 5),
    "retention_days": (0, 36_500),
    "sample_size": (0, 10**9),
    "schedule_minutes": (0, 10_080),
    "stewardship_sla_hours": (0, 8_760),
    "target_tier": (0, 4),
}

NUMBER_FIELDS: dict[str, tuple[float, float]] = {
    "dq_score": (0.0, 100.0),
    "kri_current": (-1e12, 1e12),
    "kri_green_max": (-1e12, 1e12),
    "kri_yellow_max": (-1e12, 1e12),
}

BOOLEAN_FIELDS = frozenset({
    "ai_context_approved", "attest_now", "breaking_change", "can_approve_high_risk_exception",
    "can_approve_second_line", "can_manage_admin", "can_write_auditor_findings", "create_gap_issue",
    "dry_run", "enabled", "favourite", "generate_gap_plan", "mfa_enabled", "personal_data_breach",
    "readonly_management", "retest_passed",
})

STRING_LIST_FIELDS = frozenset({"control_ids", "group_ids", "member_ids", "permissions"})
STRING_OR_LIST_FIELDS = frozenset({"members", "obligation_ids"})

_ISO_DATE_PREFIX = re.compile(r"^\d{4}-\d{2}-\d{2}(T|$)")


def _is_string_list(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def _check_date(field: str, value: Any) -> None:
    try:
        if not isinstance(value, str) or not _ISO_DATE_PREFIX.match(value):
            raise ValueError
        datetime.fromisoformat(value)
    except ValueError:
        raise ValidationError(f"{field} must be a valid date in YYYY-MM-DD format") from None


def _check_number(field: str, value: Any, low: float, high: float, whole: bool) -> None:
    kind = "a whole number" if whole else "a number"
    try:
        if isinstance(value, bool) or not isinstance(value, (int, float, str)):
            raise ValueError
        if whole and isinstance(value, float) and not value.is_integer():
            raise ValueError
        in_range = low <= (int(value) if whole else float(value)) <= high
    except (ValueError, OverflowError):
        in_range = False
    if not in_range:
        raise ValidationError(f"{field} must be {kind} between {low} and {high}")


def validate_fields(body: dict[str, Any]) -> None:
    """Raise ValidationError if any supplied field has the wrong type, range or date format."""
    for field, value in body.items():
        if value is None or value == "":
            continue
        if field in DATE_FIELDS:
            _check_date(field, value)
        elif field in INTEGER_FIELDS:
            _check_number(field, value, *INTEGER_FIELDS[field], whole=True)
        elif field in NUMBER_FIELDS:
            _check_number(field, value, *NUMBER_FIELDS[field], whole=False)
        elif field in BOOLEAN_FIELDS:
            if not isinstance(value, bool):
                raise ValidationError(f"{field} must be true or false")
        elif field in STRING_LIST_FIELDS:
            if not _is_string_list(value):
                raise ValidationError(f"{field} must be a list of text values")
        elif field in STRING_OR_LIST_FIELDS:
            if not isinstance(value, str) and not _is_string_list(value):
                raise ValidationError(f"{field} must be text or a list of text values")
        elif field == "settings":
            if not isinstance(value, dict):
                raise ValidationError("settings must be an object")
        elif field == "records":
            if not isinstance(value, list) or not all(isinstance(r, dict) for r in value):
                raise ValidationError("records must be a list of objects")
        elif not isinstance(value, str):
            raise ValidationError(f"{field} must be text")

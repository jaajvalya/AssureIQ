"""Core shared kernel for AssureIQ: errors, cryptography, and Three Lines RBAC/SoD."""

from app.core.crypto import new_id, sha256_hex, utc_now_iso
from app.core.errors import (
    AuthorityMatrixError,
    ComplianceError,
    NotFoundError,
    SegregationOfDutiesError,
    ThreeLinesReadOnlyError,
    ValidationError,
)
from app.core.rbac import PERSONAS, get_persona, require_auditor_role, require_management_write

__all__ = [
    "AuthorityMatrixError",
    "ComplianceError",
    "NotFoundError",
    "PERSONAS",
    "SegregationOfDutiesError",
    "ThreeLinesReadOnlyError",
    "ValidationError",
    "get_persona",
    "new_id",
    "require_auditor_role",
    "require_management_write",
    "sha256_hex",
    "utc_now_iso",
]

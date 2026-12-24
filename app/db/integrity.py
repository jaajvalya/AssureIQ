"""Translate SQLite constraint failures into client-safe domain errors."""

from __future__ import annotations

import re
import sqlite3

from app.core.errors import ComplianceError, ConflictError, ValidationError


def to_domain_error(exc: sqlite3.IntegrityError) -> ComplianceError:
    """Map a constraint failure to a 400 or 409 without exposing table names or SQL."""
    message = str(exc)

    allowed = re.match(r"CHECK constraint failed: (\w+) IN \((.+)\)", message)
    if allowed:
        return ValidationError(f"{allowed.group(1)} must be one of: {allowed.group(2).replace(chr(39), '')}")

    column = re.match(r"(UNIQUE|NOT NULL) constraint failed: \w+\.(\w+)", message)
    if column and column.group(1) == "UNIQUE":
        return ConflictError(f"A record with this {column.group(2)} already exists")
    if column:
        return ValidationError(f"{column.group(2)} is required")

    if message.startswith("FOREIGN KEY"):
        return ValidationError("The request refers to a record that does not exist")
    return ValidationError("The request contains a value that is not allowed")

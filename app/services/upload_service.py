"""File upload: documents kept in the database, and CSV lists imported into assets or issues."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import logging
import re
import sqlite3
from datetime import date
from typing import Any, Callable

from app.core.crypto import new_id, utc_now_iso
from app.core.errors import ConflictError, NotFoundError, ValidationError
from app.db.audit_log import append_audit_log
from app.services.evidence_service import UPLOADED_FILE_EVIDENCE, create_control_evidence

logger = logging.getLogger("pramaan")

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_ROWS = 5000
MAX_TEXT = 500
SHOWN_ERRORS = 5
ISSUE_SOURCE = "File upload"

_ZIP = b"PK\x03\x04"
# Allowed file types and the bytes each must start with. Text files are checked by decoding them.
_SIGNATURES: dict[str, bytes] = {
    ".pdf": b"%PDF-", ".docx": _ZIP, ".xlsx": _ZIP, ".pptx": _ZIP,
    ".png": b"\x89PNG\r\n\x1a\n", ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff", ".csv": b"", ".txt": b"",
}


def _text(value: str) -> str:
    if len(value) > MAX_TEXT:
        raise ValueError(f"must be at most {MAX_TEXT} characters")
    return value


def _area(value: str) -> str:
    if not re.fullmatch(r"A(0[1-9]|10)", value.upper()):
        raise ValueError("must be A01 to A10")
    return value.upper()


def _severity(value: str) -> str:
    if value.lower() not in ("critical", "high", "medium", "low"):
        raise ValueError("must be critical, high, medium or low")
    return value.lower()


def _date(value: str) -> str:
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise ValueError("must be a date such as 2027-01-31") from None


def _days(value: str) -> int:
    if not re.fullmatch(r"[0-9]{1,5}", value) or int(value) > 36_500:
        raise ValueError("must be a whole number of days up to 36500")
    return int(value)


# Columns accepted in each list. The first one is required and identifies the row on a later upload.
LIST_COLUMNS: dict[str, dict[str, Callable[[str], Any]]] = {
    "assets": {
        "name": _text, "asset_type": _text, "domain": _text, "owner": _text, "steward": _text,
        "classification": _text, "area": _area, "retention_days": _days,
    },
    "issues": {
        "title": _text, "severity": _severity, "owner": _text, "due_date": _date, "control_id": _text,
        "area": _area, "action_plan": _text,
    },
}
_ASSET_DB_COLUMNS = {"classification": "classification_tags", "area": "platform_area"}


def _decode(content: bytes) -> str:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("cp1252", errors="replace")  # Excel's usual encoding for plain CSV.
    if "\0" in text:
        raise ValidationError("This is not a plain text file. Save it again as CSV UTF-8.")
    return text


def _check_file(filename: str, content: bytes) -> str:
    """Return a clean file name, or refuse a file whose type is not allowed or does not match its name."""
    name = re.split(r"[/\\]", filename)[-1].strip()
    if not name or len(name) > 200 or not name.isprintable():
        raise ValidationError("The file needs a name of up to 200 characters")
    extension = f".{name.rpartition('.')[2].lower()}" if "." in name else ""
    if extension not in _SIGNATURES:
        raise ValidationError(f"This file type is not accepted. Use one of: {', '.join(e[1:] for e in _SIGNATURES)}")
    if not content:
        raise ValidationError("The file is empty")
    if len(content) > MAX_UPLOAD_BYTES:
        raise ValidationError(f"Files can be up to {MAX_UPLOAD_BYTES // 1024 // 1024} MB")
    if not content.startswith(_SIGNATURES[extension]):
        raise ValidationError(f"The content of this file does not match its {extension} name")
    if not _SIGNATURES[extension]:
        _decode(content)
    return name


def _parse_list(purpose: str, content: bytes) -> list[dict[str, Any]]:
    """Read and check every row first, so a file with a mistake imports nothing."""
    columns = LIST_COLUMNS[purpose]
    key = next(iter(columns))
    text = _decode(content)
    first_line = text.partition("\n")[0]
    delimiter = ";" if ";" in first_line and "," not in first_line else ","
    rows: list[dict[str, Any]] = []
    errors: list[str] = []
    try:
        reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter)
        header = [re.sub(r"[\s_]+", "_", (name or "").strip().lower()) for name in reader.fieldnames or []]
        unknown = [name or "(blank)" for name in header if name not in columns]
        if unknown or key not in header or len(set(header)) != len(header):
            detail = f" Not recognised: {', '.join(unknown[:SHOWN_ERRORS])}." if unknown else ""
            raise ValidationError(f"The first row must name the columns, once each, including '{key}'.{detail} Allowed: {', '.join(columns)}.")
        reader.fieldnames = header
        for raw in reader:
            if None in raw:
                errors.append(f"Row {reader.line_num}: has more values than there are columns")
                continue
            values = {name: value.strip() for name, value in raw.items() if value and value.strip()}
            if not values:
                continue
            row: dict[str, Any] = {}
            for name, value in values.items():
                try:
                    row[name] = columns[name](value)
                except ValueError as err:
                    errors.append(f"Row {reader.line_num}: {name} {err}")
            if key not in values:
                errors.append(f"Row {reader.line_num}: {key} is missing")
            rows.append({**row, "_line": reader.line_num})
            if len(rows) > MAX_ROWS:
                raise ValidationError(f"A list can have up to {MAX_ROWS} rows. Split the file and try again.")
    except csv.Error as err:
        raise ValidationError(f"The CSV could not be read: {err}") from None
    _raise_row_errors(errors)
    if not rows:
        raise ValidationError("The file has no rows to import")
    return rows


def _raise_row_errors(errors: list[str]) -> None:
    if errors:
        more = f" And {len(errors) - SHOWN_ERRORS} more." if len(errors) > SHOWN_ERRORS else ""
        raise ValidationError(f"Nothing was imported. {'. '.join(errors[:SHOWN_ERRORS])}.{more}")


def _import_assets(conn: sqlite3.Connection, rows: list[dict[str, Any]], now: str) -> tuple[int, int]:
    created = updated = 0
    for row in rows:
        domain = row.get("domain", "Not set")
        urn = f"urn:upload:asset:{domain}:{row['name']}".lower()
        values = {_ASSET_DB_COLUMNS.get(k, k): v for k, v in row.items() if k != "_line"}
        if conn.execute("SELECT 1 FROM assets WHERE urn = ?", (urn,)).fetchone():
            assignments = ", ".join(f"{column} = ?" for column in values)  # Names come from LIST_COLUMNS, never the file.
            conn.execute(f"UPDATE assets SET {assignments} WHERE urn = ?", (*values.values(), urn))
            updated += 1
            continue
        full = {
            "id": new_id("AST", 8), "urn": urn, "asset_type": "Not set", "platform_area": "A01", "domain": domain,
            "owner": "Unassigned", "steward": "Unassigned", "classification_tags": "Unclassified", "purpose_tags": "none",
            "retention_days": 0, "residency": "Not set", "zone": "not set", "registered": 1, "abac_protected": 0,
            "dq_score": None, "source": "upload", "created_at": now, **values,
        }
        conn.execute(f"INSERT INTO assets ({', '.join(full)}) VALUES ({', '.join('?' * len(full))})", tuple(full.values()))
        created += 1
    return created, updated


def _import_issues(conn: sqlite3.Connection, rows: list[dict[str, Any]], now: str, filename: str) -> tuple[int, int]:
    controls = {c["id"].upper(): c for c in conn.execute("SELECT id, platform_area FROM controls").fetchall()}
    _raise_row_errors([
        f"Row {row['_line']}: control '{row['control_id']}' does not exist"
        for row in rows if row.get("control_id") and row["control_id"].upper() not in controls
    ])
    created = updated = 0
    for row in rows:
        values = {("platform_area" if k == "area" else k): v for k, v in row.items() if k != "_line"}
        if "control_id" in values:
            control = controls[values["control_id"].upper()]
            values["control_id"] = control["id"]
            values.setdefault("platform_area", control["platform_area"])
        old = conn.execute("SELECT id FROM issues WHERE source = ? AND title = ?", (ISSUE_SOURCE, row["title"])).fetchone()
        if old:
            # The status is left alone, so an upload can never close or reopen an issue.
            assignments = ", ".join(f"{column} = ?" for column in values)
            conn.execute(f"UPDATE issues SET {assignments}, updated_at = ? WHERE id = ?", (*values.values(), now, old["id"]))
            updated += 1
            continue
        full = {
            "id": new_id("ISS", 8), "source": ISSUE_SOURCE, "platform_area": "Not set", "severity": "medium",
            "owner": "Unassigned", "due_date": "", "action_plan": f"Imported from {filename}", "status": "open",
            "created_at": now, "updated_at": now, **values,
        }
        conn.execute(f"INSERT INTO issues ({', '.join(full)}) VALUES ({', '.join('?' * len(full))})", tuple(full.values()))
        created += 1
    return created, updated


def save_upload(
    conn: sqlite3.Connection, actor: dict[str, Any], *, filename: str, purpose: str, control_id: str, content: bytes
) -> dict[str, Any]:
    """Store one file and, depending on its purpose, record evidence or import its rows. All or nothing."""
    if purpose != "document" and purpose not in LIST_COLUMNS:
        raise ValidationError("Choose what the file is: a document, an asset list or an issue list")
    name = _check_file(filename, content)
    digest = hashlib.sha256(content).hexdigest()
    file_id, now, evidence_id = new_id("FILE", 10), utc_now_iso(), None

    if purpose == "document":
        if control_id and not conn.execute("SELECT 1 FROM controls WHERE id = ?", (control_id,)).fetchone():
            raise ValidationError(f"Control '{control_id}' does not exist")
        same = conn.execute(
            "SELECT id FROM uploaded_files WHERE sha256 = ? AND purpose = 'document' AND control_id = ?", (digest, control_id)
        ).fetchone()
        if same:
            raise ConflictError(f"This file was already uploaded as {same['id']}")
        result = "Stored"
        if control_id:
            payload = json.dumps({"file_id": file_id, "filename": name, "size_bytes": len(content), "sha256": digest}, sort_keys=True)
            evidence_id = create_control_evidence(
                conn, control_id=control_id, title=f"Uploaded file: {name}", evidence_type=UPLOADED_FILE_EVIDENCE,
                payload_content=payload, collector=actor["name"],
            )
            result = f"Stored as evidence {evidence_id}"
    else:
        if not name.lower().endswith(".csv"):
            raise ValidationError("Lists must be CSV files. In Excel, choose Save As and then CSV UTF-8.")
        rows = _parse_list(purpose, content)
        created, updated = _import_assets(conn, rows, now) if purpose == "assets" else _import_issues(conn, rows, now, name)
        control_id = ""
        result = f"{created} added, {updated} updated"

    conn.execute(
        """INSERT INTO uploaded_files (id, filename, purpose, control_id, evidence_id, size_bytes, sha256, content,
               result, uploaded_by, uploaded_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (file_id, name, purpose, control_id, evidence_id, len(content), digest, content, result, actor["name"], now),
    )
    append_audit_log(
        conn, actor["name"], actor["role"], "FILE_UPLOADED", "file", file_id, None,
        {"filename": name, "purpose": purpose, "sha256": digest, "control_id": control_id, "evidence_id": evidence_id, "result": result},
    )
    conn.commit()
    logger.info("File upload: %s. %s.", name, result, extra={"category": "connector"})
    return {"id": file_id, "filename": name, "evidence_id": evidence_id, "result": result}


def list_uploads(conn: sqlite3.Connection, limit: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        """SELECT id, filename, purpose, control_id, evidence_id, size_bytes, sha256, result, uploaded_by, uploaded_at
           FROM uploaded_files ORDER BY uploaded_at DESC, rowid DESC LIMIT ?""", (limit,),
    )
    return [dict(row) for row in rows]


def read_upload(conn: sqlite3.Connection, file_id: str) -> tuple[str, bytes]:
    row = conn.execute("SELECT filename, content, sha256 FROM uploaded_files WHERE id = ?", (file_id,)).fetchone()
    if row is None:
        raise NotFoundError(f"File '{file_id}' not found")
    if hashlib.sha256(row["content"]).hexdigest() != row["sha256"]:
        raise ConflictError("This file has changed since it was uploaded, so it cannot be trusted")
    return row["filename"], row["content"]

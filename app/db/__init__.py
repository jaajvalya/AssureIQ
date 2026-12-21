"""Database persistence package: SQLite connection management, schema DDL, and hash-chained audit log."""

from app.db.audit_log import append_audit_log, verify_audit_chain
from app.db.connection import get_conn, get_db_path, row_to_dict, rows_to_list, set_db_path
from app.db.schema import ALL_TABLES, SCHEMA_SQL, init_db

__all__ = [
    "ALL_TABLES",
    "SCHEMA_SQL",
    "append_audit_log",
    "get_conn",
    "get_db_path",
    "init_db",
    "row_to_dict",
    "rows_to_list",
    "set_db_path",
    "verify_audit_chain",
]

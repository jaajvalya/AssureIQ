"""Centralized environment-aware configuration for Attestra EDP Compliance Platform."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    repo_root: Path
    data_dir: Path
    db_path: Path
    static_dir: Path
    host: str
    port: int
    quiet_logs: bool
    ai_deployer_min_retention_days: int = 180
    gdpr_breach_clock_hours: int = 72
    allowed_hosts: tuple[str, ...] = ()
    cookie_secure: bool = False
    log_dir: Path = Path("data/logs")
    log_retention_days: int = 90
    mongodb_uri: str = field(default="", repr=False)  # Can hold a password, so it is never printed.
    mongodb_database: str = "pramaan"


def _load_env_file(path: Path) -> None:
    """Read PRAMAAN_* lines from a local .env file. Real environment variables win."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        name, separator, value = line.strip().partition("=")
        if separator and name.strip().startswith("PRAMAAN_"):
            os.environ.setdefault(name.strip(), value.strip().strip("\"'"))


def load_settings() -> Settings:
    repo_root = Path(__file__).resolve().parent.parent
    _load_env_file(repo_root / ".env")
    data_dir = Path(os.environ.get("PRAMAAN_DATA_DIR", str(repo_root / "data")))
    db_path = Path(os.environ.get("PRAMAAN_DB_PATH", str(data_dir / "pramaan_compliance.db")))
    static_dir = Path(__file__).resolve().parent / "static"
    return Settings(
        repo_root=repo_root,
        data_dir=data_dir,
        db_path=db_path,
        static_dir=static_dir,
        host=os.environ.get("PRAMAAN_HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", os.environ.get("PRAMAAN_PORT", "8787"))),
        quiet_logs=os.environ.get("PRAMAAN_QUIET", "0") == "1",
        # Set to 1 when served over HTTPS, so browsers never send the session cookie unencrypted.
        cookie_secure=os.environ.get("PRAMAAN_COOKIE_SECURE", "0") == "1",
        # Extra DNS names this server is reached by; localhost and IP addresses always work.
        allowed_hosts=tuple(
            h.strip().lower() for h in os.environ.get("PRAMAAN_ALLOWED_HOSTS", "").split(",") if h.strip()
        ),
        log_dir=Path(os.environ.get("PRAMAAN_LOG_DIR", str(data_dir / "logs"))),
        log_retention_days=max(1, int(os.environ.get("PRAMAAN_LOG_RETENTION_DAYS", "90"))),
        mongodb_uri=os.environ.get("PRAMAAN_MONGODB_URI", ""),
        mongodb_database=os.environ.get("PRAMAAN_MONGODB_DATABASE", "") or "pramaan",
    )


SETTINGS = load_settings()

"""Centralized environment-aware configuration for AssureIQ EDP Compliance Platform."""

from __future__ import annotations

import os
from dataclasses import dataclass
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


def load_settings() -> Settings:
    repo_root = Path(__file__).resolve().parent.parent
    data_dir = Path(os.environ.get("ASSUREIQ_DATA_DIR", str(repo_root / "data")))
    db_path = Path(os.environ.get("ASSUREIQ_DB_PATH", str(data_dir / "assureiq_compliance.db")))
    static_dir = Path(__file__).resolve().parent / "static"
    return Settings(
        repo_root=repo_root,
        data_dir=data_dir,
        db_path=db_path,
        static_dir=static_dir,
        host=os.environ.get("ASSUREIQ_HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", os.environ.get("ASSUREIQ_PORT", "8787"))),
        quiet_logs=os.environ.get("ASSUREIQ_QUIET", "0") == "1",
    )


SETTINGS = load_settings()

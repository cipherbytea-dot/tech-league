"""Uji asap skrip seed demo pada database SQLite sementara."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEED_SCRIPT = ROOT / "scripts" / "seed_demo_run.py"


def test_seed_demo_run_mengisi_database_sqlite_baru(tmp_path: Path) -> None:
    database = tmp_path / "telisik.db"
    environment = os.environ.copy()
    environment.update(
        {
            "APP_ENV": "development",
            "DATABASE_URL": f"sqlite+aiosqlite:///{database.as_posix()}",
            "DEMO_PASSWORD": "rahasia-demo-uji",
            "STORAGE_ROOT": str(tmp_path / "documents"),
        }
    )
    result = subprocess.run(
        [sys.executable, str(SEED_SCRIPT)],
        cwd=ROOT / "backend",
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stderr or result.stdout
    assert database.is_file()
    assert database.stat().st_size > 0

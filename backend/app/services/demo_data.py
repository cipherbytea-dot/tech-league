"""Konstanta data demo sintetis yang dipakai seed dan pemutar ulang.

Semua nilai di sini sintetis. Tidak ada data proposal asli, tidak ada kredensial
nyata; kata sandi demo dibaca dari ``DEMO_PASSWORD`` di lingkungan, bukan dari
berkas ini.
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
FIXTURE_PATH = REPO_ROOT / "fixtures" / "api" / "tracking" / "demo_run.json"

# UUID tetap supaya seed berulang memperbarui baris yang sama, bukan menambah.
DEMO_NAMESPACE = uuid.UUID("3f0f8d1a-0c25-4f77-9f8e-6a1d2c3b4a59")

PENGUSUL_EMAIL = "pengusul@telisik.example"
PENINJAU_EMAIL = "peninjau@telisik.example"


def demo_id(name: str) -> uuid.UUID:
    """UUID tetap untuk satu nama demo."""
    return uuid.uuid5(DEMO_NAMESPACE, name)


PROJECT_ID = demo_id("project:pdp-2026")
SEED_RUN_ID = demo_id("run:pdp-2026-01")


def load_fixture() -> dict[str, Any]:
    """Baca skenario demo sintetis dari ``fixtures/``."""
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))

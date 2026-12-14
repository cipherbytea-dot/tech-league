"""Putar ulang skenario demo ke basis data dengan jeda agar panel terlihat hidup.

Dijalankan dari terminal lain saat backend hidup::

    cd backend && uv run python ../scripts/replay_run_events.py

Setiap putar ulang menutup run demo lama dan membuka run baru, lalu mengalirkan
event lewat jalur tulis yang sama dengan agen. Muat ulang halaman panel untuk
melihat run baru. Alat demo, bukan endpoint produksi.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.config import load_settings  # noqa: E402
from app.services.demo_replay import DemoNotSeeded, replay_demo  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--speed",
        type=float,
        default=1.0,
        help="pengali kecepatan; 2 berarti dua kali lebih cepat",
    )
    args = parser.parse_args()
    try:
        run_id = asyncio.run(replay_demo(load_settings(), speed=args.speed))
    except DemoNotSeeded as error:
        raise SystemExit(str(error)) from error
    print(f"Run demo baru : {run_id}")
    print("Muat ulang halaman panel untuk melihat run ini.")
    print("Putar ulang selesai.")


if __name__ == "__main__":
    main()

"""Jalankan backend Telisik dengan event loop yang kompatibel Windows."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT / "backend"


def configure_event_loop() -> None:
    """Pakai Selector di Windows agar psycopg/PostgreSQL tidak menolak Proactor."""
    if sys.platform != "win32":
        return
    policy_type = getattr(asyncio, "WindowsSelectorEventLoopPolicy", None)
    if policy_type is not None:
        asyncio.set_event_loop_policy(policy_type())


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Jalankan server backend Telisik.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--reload", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    if str(BACKEND_DIR) not in sys.path:
        sys.path.insert(0, str(BACKEND_DIR))
    configure_event_loop()
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        app_dir=str(BACKEND_DIR),
        log_level="info",
    )


if __name__ == "__main__":
    main()

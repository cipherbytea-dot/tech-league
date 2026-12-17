"""Penyimpanan berkas unggahan lokal dengan kunci relatif kontrak §1.7."""

from __future__ import annotations

from pathlib import Path

DEFAULT_STORAGE_ROOT = Path(__file__).resolve().parents[2] / ".local" / "documents"


def default_storage_root() -> Path:
    """Akar penyimpanan bawaan di ``backend/.local/documents``."""
    return DEFAULT_STORAGE_ROOT


def resolve_storage_path(storage_key: str, root: str | Path | None = None) -> Path:
    """Petakan kunci relatif ke berkas nyata; jalur absolut lama dipakai apa adanya."""
    key = Path(storage_key)
    if key.is_absolute():
        return key
    base = Path(root) if root else DEFAULT_STORAGE_ROOT
    return base / key


def write_storage_file(storage_key: str, data: bytes, root: str | Path | None = None) -> Path:
    """Tulis berkas baru tanpa menimpa berkas yang sudah ada."""
    target = resolve_storage_path(storage_key, root)
    target.parent.mkdir(parents=True, exist_ok=True)
    created = False
    try:
        # Mode "xb" gagal bila target sudah ada, menjaga berkas lama tetap utuh.
        with target.open("xb") as handle:
            created = True
            handle.write(data)
    except BaseException:
        if created:
            try:
                target.unlink(missing_ok=True)
            except OSError:
                pass
        raise
    return target


def remove_storage_file(storage_key: str, root: str | Path | None = None) -> None:
    """Hapus berkas bila masih ada; dipakai saat transaksi basis data gagal."""
    target = resolve_storage_path(storage_key, root)
    if target.exists() and target.is_file():
        target.unlink()

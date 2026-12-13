"""Cache metadata dengan masa simpan, tanpa skema basis data baru.

Kontrak meminta cache 7 hari per kueri ternormalisasi. Implementasi di sini
adalah antarmuka kecil yang bisa disuntik: uji memakai :class:`NullCache` atau
:class:`MemoryCache`, sedangkan aplikasi memakai memori + berkas.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Protocol

DEFAULT_TTL_SECONDS = 7 * 24 * 60 * 60


class Cache(Protocol):
    """Antarmuka cache yang dipakai klien metadata."""

    def get(self, key: str) -> Any | None: ...

    def set(self, key: str, value: Any) -> None: ...


class NullCache:
    """Cache yang tidak menyimpan apa pun."""

    def get(self, key: str) -> Any | None:
        return None

    def set(self, key: str, value: Any) -> None:
        return None


class MemoryCache:
    """Cache dalam memori dengan masa simpan berbasis jam monotonik."""

    def __init__(
        self,
        ttl_seconds: int = DEFAULT_TTL_SECONDS,
        *,
        clock: Any = None,
    ) -> None:
        self._ttl = ttl_seconds
        self._clock = clock or time.monotonic
        self._items: dict[str, tuple[float, Any]] = {}

    def get(self, key: str) -> Any | None:
        item = self._items.get(key)
        if item is None:
            return None
        expires_at, value = item
        if self._clock() >= expires_at:
            self._items.pop(key, None)
            return None
        return value

    def set(self, key: str, value: Any) -> None:
        self._items[key] = (self._clock() + self._ttl, value)


class FileCache:
    """Cache JSON per kunci di satu direktori, aman untuk proses tunggal."""

    def __init__(
        self,
        directory: str | Path,
        ttl_seconds: int = DEFAULT_TTL_SECONDS,
        *,
        clock: Any = None,
    ) -> None:
        self._directory = Path(directory)
        self._ttl = ttl_seconds
        self._clock = clock or time.time

    def get(self, key: str) -> Any | None:
        path = self._path(key)
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            stored_at = float(payload["stored_at"])
            value = payload["value"]
        except (OSError, ValueError, KeyError, TypeError):
            return None
        if self._clock() - stored_at >= self._ttl:
            return None
        return value

    def set(self, key: str, value: Any) -> None:
        try:
            self._directory.mkdir(parents=True, exist_ok=True)
            payload = {"stored_at": self._clock(), "value": value}
            handle, temporary = tempfile.mkstemp(
                dir=self._directory,
                prefix=".tmp-",
                suffix=".json",
            )
            try:
                with os.fdopen(handle, "w", encoding="utf-8") as stream:
                    json.dump(payload, stream, ensure_ascii=False)
                os.replace(temporary, self._path(key))
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)
        except OSError:
            return None

    def _path(self, key: str) -> Path:
        digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
        return self._directory / f"{digest}.json"


class CompositeCache:
    """Cache berlapis: lapisan pertama yang hit dipromosikan ke lapisan atas."""

    def __init__(self, caches: Sequence[Cache]) -> None:
        if not caches:
            raise ValueError("Cache berlapis butuh minimal satu lapisan.")
        self._caches = list(caches)

    def get(self, key: str) -> Any | None:
        for index, cache in enumerate(self._caches):
            value = cache.get(key)
            if value is None:
                continue
            for upper in self._caches[:index]:
                upper.set(key, value)
            return value
        return None

    def set(self, key: str, value: Any) -> None:
        for cache in self._caches:
            cache.set(key, value)


def build_default_cache(directory: str | Path | None) -> Cache:
    """Bangun cache memori + berkas; berkas dilewati bila direktori kosong."""
    memory = MemoryCache()
    if not directory:
        return memory
    return CompositeCache([memory, FileCache(directory)])

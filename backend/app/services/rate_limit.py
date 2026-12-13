"""Pembatas laju sederhana dalam memori untuk percobaan login.

Satu proses backend melayani demo, jadi jendela geser di memori cukup. Bila
backend diperbesar ke beberapa replika, penggantinya harus penyimpanan bersama
(misalnya Redis); perilaku kontrak ``429 RATE_LIMITED`` tetap sama.

Pemeriksaan bersifat sinkron dan dipanggil dari satu event loop, sehingga tidak
butuh kunci. Fungsi ini tidak menyentuh jaringan dan dapat diuji langsung.
"""

from __future__ import annotations

import time
from collections import deque
from collections.abc import Callable

DEFAULT_MAX_KEYS = 10_000


class SlidingWindowLimiter:
    """Batasi jumlah percobaan per kunci dalam jendela waktu bergulir."""

    def __init__(
        self,
        limit: int,
        window_seconds: float = 60.0,
        *,
        clock: Callable[[], float] = time.monotonic,
        max_keys: int = DEFAULT_MAX_KEYS,
    ) -> None:
        if limit < 1:
            raise ValueError("limit minimal 1")
        if window_seconds <= 0:
            raise ValueError("window_seconds harus positif")
        if max_keys < 1:
            raise ValueError("max_keys minimal 1")
        self._limit = limit
        self._window = window_seconds
        self._clock = clock
        self._max_keys = max_keys
        self._hits: dict[str, deque[float]] = {}

    @property
    def limit(self) -> int:
        return self._limit

    def allow(self, key: str) -> bool:
        """Catat satu percobaan; kembalikan ``False`` bila kuota terlampaui."""
        now = self._clock()
        hits = self._prune(key, now)
        if len(hits) >= self._limit:
            return False

        if key not in self._hits:
            self._evict_if_full()
            self._hits[key] = hits
        hits.append(now)
        return True

    def retry_after(self, key: str) -> int:
        """Detik sampai slot berikutnya terbuka; nol bila masih ada slot."""
        now = self._clock()
        hits = self._prune(key, now)
        if len(hits) < self._limit:
            return 0
        sisa = self._window - (now - hits[0])
        return max(1, int(sisa) + (1 if sisa % 1 else 0))

    def reset(self, key: str | None = None) -> None:
        """Kosongkan satu kunci atau seluruh penghitung; dipakai uji."""
        if key is None:
            self._hits.clear()
            return
        self._hits.pop(key, None)

    def _prune(self, key: str, now: float) -> deque[float]:
        hits = self._hits.get(key)
        if hits is None:
            return deque()
        batas = now - self._window
        while hits and hits[0] <= batas:
            hits.popleft()
        return hits

    def _evict_if_full(self) -> None:
        # Penyemprot surel acak tidak boleh menumbuhkan kamus tanpa batas.
        if len(self._hits) < self._max_keys:
            return
        tertua = next(iter(self._hits))
        self._hits.pop(tertua, None)


def client_key(scope: str, value: str) -> str:
    """Kunci pembatas; dipisah per sumbu (IP atau surel)."""
    return f"{scope}:{value.strip().lower()}"

"""Lapisan ``ReasoningProvider`` untuk panggilan model AI opsional.

Penyedia kompatibel OpenAI (chat completions) lewat ``httpx`` langsung, tanpa
dependensi SDK baru. Kegagalan jaringan atau keluaran rusak dipetakan ke nilai
aman sehingga pemanggil memakai fallback deterministik. Isi proposal tidak
pernah ditulis ke log.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import httpx

from app.config import (
    DEFAULT_LLM_CONNECT_TIMEOUT_SECONDS,
    DEFAULT_LLM_HEALTHCHECK_TIMEOUT_SECONDS,
    DEFAULT_LLM_TIMEOUT_SECONDS,
    Settings,
)
from app.services.http import UpstreamError, post_json
from app.tools.envelope import PARSE_FAILED, ToolError

logger = logging.getLogger(__name__)

CHAT_COMPLETIONS_PATH = "/chat/completions"
DEFAULT_SERVICE_NAME = "Layanan model AI"
LLM_RETRY_DELAYS: tuple[float, ...] = (1.0,)
UPSTREAM_REJECTED = "UPSTREAM_REJECTED"
INVALID_RESPONSE = "INVALID_RESPONSE"
PROVIDER_NOT_CONFIGURED = "provider_not_configured"


@dataclass(frozen=True)
class CompletionResult:
    """Hasil panggilan model beserta kode galat yang aman ditampilkan."""

    text: str | None
    error_code: str | None = None

    @property
    def ok(self) -> bool:
        return self.error_code is None and self.text is not None


@dataclass(frozen=True)
class JsonCompletionResult:
    """Hasil panggilan model yang sudah diparse menjadi JSON."""

    value: Any | None
    error_code: str | None = None

    @property
    def ok(self) -> bool:
        return self.error_code is None


RULE_EXTRACTION_SYSTEM_PROMPT = (
    "Anda mengekstrak aturan pemeriksaan proposal dari panduan resmi. "
    "Balas hanya JSON array tanpa teks lain. Setiap elemen objek dengan medan: "
    "code (huruf besar, angka, garis bawah; cocok ^[A-Z][A-Z0-9_]{2,63}$), "
    "title, requirement, "
    "category salah satu dari: format, struktur, sitasi, angka, administratif; "
    "check_method salah satu dari: pasti, perkiraan, model; "
    "severity salah satu dari: penggugur, catatan; "
    "params objek JSON; guide_page bilangan bulat atau null. "
    "Gunakan check_method 'model' dan severity 'catatan' untuk aturan yang "
    "ditafsirkan dari prosa. Jangan mengarang aturan yang tidak tertulis."
)

PROPOSAL_SYSTEM_PROMPT = (
    "Anda menyusun usulan perbaikan terstruktur untuk satu temuan pemeriksaan. "
    'Balas hanya satu objek JSON {"action": ..., "params": {...}} tanpa teks lain. '
    "action wajib salah satu dari: set_margin, set_font_family, set_font_size, "
    "set_line_spacing, normalize_citation_style. "
    "params: set_margin {side: top|right|bottom|left, cm: angka}; "
    "set_font_family {family: teks}; set_font_size {pt: angka}; "
    "set_line_spacing {value: angka}; normalize_citation_style {style: apa|ieee}. "
    "Jangan memakai aksi lain."
)


class ReasoningProvider:
    """Satu pintu panggilan model AI bergaya OpenAI chat completions."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        timeout: float = DEFAULT_LLM_TIMEOUT_SECONDS,
        client: httpx.AsyncClient | None = None,
        sleep: Callable[[float], Any] | None = None,
        retry_delays: Sequence[float] = LLM_RETRY_DELAYS,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._timeout = timeout
        self._client = client
        self._sleep = sleep
        self._retry_delays = tuple(retry_delays)

    @property
    def available(self) -> bool:
        return bool(self._base_url and self._api_key and self._model)

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float | None = None,
        caller: str = "unknown",
    ) -> str | None:
        """Kembalikan teks jawaban model, atau ``None`` bila gagal."""
        result = await self.complete_result(
            messages,
            temperature=temperature,
            caller=caller,
        )
        return result.text

    async def complete_result(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
        timeout: float | None = None,
        retry_delays: Sequence[float] | None = None,
        caller: str = "unknown",
    ) -> CompletionResult:
        """Panggil model dan kembalikan teks beserta kode galat yang aman."""
        if not self.available:
            return CompletionResult(None, PROVIDER_NOT_CONFIGURED)
        body: dict[str, Any] = {"model": self._model, "messages": messages}
        if temperature is not None:
            body["temperature"] = temperature
        if max_tokens is not None:
            body["max_tokens"] = max_tokens
        headers = {"Authorization": f"Bearer {self._api_key}"}
        client = self._client or httpx.AsyncClient()
        total_timeout = self._timeout if timeout is None else timeout
        delays = self._retry_delays if retry_delays is None else tuple(retry_delays)
        try:
            response = await post_json(
                client,
                f"{self._base_url}{CHAT_COMPLETIONS_PATH}",
                json_body=body,
                headers=headers,
                timeout=_build_timeout(total_timeout),
                retry_delays=delays,
                sleep=self._sleep,
                fail_fast_connect=True,
                service_name=DEFAULT_SERVICE_NAME,
            )
        except UpstreamError as error:
            # Hanya metadata galat yang dicatat; pesan dan isi tidak pernah ditulis.
            logger.warning(
                "Panggilan model AI gagal: caller=%s code=%s attempts=%s duration_ms=%s",
                caller,
                error.code,
                error.attempts,
                error.last_attempt_ms if error.last_attempt_ms is not None else error.latency_ms,
            )
            return CompletionResult(None, error.code)
        finally:
            if self._client is None:
                await client.aclose()
        if response.status != 200:
            logger.warning(
                "Panggilan model AI ditolak: caller=%s code=%s attempts=%s duration_ms=%s",
                caller,
                UPSTREAM_REJECTED,
                response.attempts,
                response.latency_ms,
            )
            return CompletionResult(None, UPSTREAM_REJECTED)
        content = _message_content(response.body)
        if content is None:
            logger.warning(
                "Panggilan model AI gagal: caller=%s code=%s attempts=%s duration_ms=%s",
                caller,
                INVALID_RESPONSE,
                response.attempts,
                response.latency_ms,
            )
            return CompletionResult(None, INVALID_RESPONSE)
        return CompletionResult(content, None)

    async def complete_json_result(
        self,
        prompt: str,
        *,
        system: str | None = None,
        caller: str = "unknown",
    ) -> JsonCompletionResult:
        """Kirim satu prompt dan kembalikan JSON beserta kode galat."""
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        result = await self.complete_result(messages, caller=caller)
        if not result.ok:
            return JsonCompletionResult(None, result.error_code or INVALID_RESPONSE)
        parsed = parse_json_content(result.text or "")
        if parsed is None:
            return JsonCompletionResult(None, INVALID_RESPONSE)
        return JsonCompletionResult(parsed, None)

    async def complete_json(
        self,
        prompt: str,
        *,
        system: str | None = None,
    ) -> Any | None:
        """Kirim satu prompt dan kembalikan JSON yang sudah diparse."""
        result = await self.complete_json_result(prompt, system=system)
        return result.value

    async def probe(self) -> CompletionResult:
        """Health-check singkat tanpa retry untuk endpoint model."""
        if not self.available:
            return CompletionResult(None, PROVIDER_NOT_CONFIGURED)
        timeout = min(DEFAULT_LLM_HEALTHCHECK_TIMEOUT_SECONDS, self._timeout)
        return await self.complete_result(
            [{"role": "user", "content": "ping"}],
            temperature=0.0,
            max_tokens=1,
            timeout=timeout,
            retry_delays=(),
            caller="health_check",
        )


def _build_timeout(total_seconds: float) -> httpx.Timeout:
    connect = min(DEFAULT_LLM_CONNECT_TIMEOUT_SECONDS, total_seconds)
    return httpx.Timeout(total_seconds, connect=connect)


def _iso_z(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


async def check_llm_health(provider: ReasoningProvider | None) -> dict[str, Any]:
    """Jalankan satu health-check; hasilnya aman dibaca endpoint meta."""
    if provider is None or not provider.available:
        return {
            "configured": False,
            "reachable": None,
            "last_error": None,
            "checked_at": None,
        }
    try:
        result = await provider.probe()
    except Exception:  # pragma: no cover - jaring pengaman startup
        return {
            "configured": True,
            "reachable": False,
            "last_error": UPSTREAM_REJECTED,
            "checked_at": _iso_z(datetime.now(UTC)),
        }
    return {
        "configured": True,
        "reachable": result.ok,
        "last_error": result.error_code,
        "checked_at": _iso_z(datetime.now(UTC)),
    }


def _message_content(body: Any) -> str | None:
    if not isinstance(body, dict):
        return None
    choices = body.get("choices")
    if not isinstance(choices, list) or not choices:
        return None
    first = choices[0]
    if not isinstance(first, dict):
        return None
    message = first.get("message")
    if not isinstance(message, dict):
        return None
    content = message.get("content")
    return content if isinstance(content, str) else None


def parse_json_content(text: str) -> Any | None:
    """Lepas pagar kode dan parse JSON; kembalikan ``None`` bila gagal."""
    cleaned = text.strip()
    if not cleaned:
        return None
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    if not cleaned:
        return None
    try:
        return json.loads(cleaned)
    except ValueError:
        pass
    start = _first_json_index(cleaned)
    if start is None:
        return None
    end = max(cleaned.rfind("}"), cleaned.rfind("]"))
    if end <= start:
        return None
    try:
        return json.loads(cleaned[start : end + 1])
    except ValueError:
        return None


def _first_json_index(text: str) -> int | None:
    positions = [index for index in (text.find("{"), text.find("[")) if index >= 0]
    return min(positions) if positions else None


class LLMRuleExtractionProvider:
    """Adaptor ``RuleExtractionProvider`` di atas ``ReasoningProvider``."""

    def __init__(self, provider: ReasoningProvider) -> None:
        self._provider = provider
        self._last_error: str | None = None

    @property
    def last_error(self) -> str | None:
        """Kode galat panggilan terakhir, bila ada."""
        return self._last_error

    async def extract_rules(
        self,
        text: str,
        *,
        source_name: str,
    ) -> list[dict[str, Any]]:
        prompt = f"Sumber panduan: {source_name}\n\nTeks panduan:\n{text}"
        result = await self._provider.complete_json_result(
            prompt,
            system=RULE_EXTRACTION_SYSTEM_PROMPT,
            caller="extract_rules",
        )
        if not result.ok:
            self._last_error = result.error_code or INVALID_RESPONSE
            raise ToolError(PARSE_FAILED, "Ekstraksi aturan dengan model gagal.")
        parsed = result.value
        if not isinstance(parsed, list):
            self._last_error = INVALID_RESPONSE
            raise ToolError(PARSE_FAILED, "Keluaran model bukan daftar aturan.")
        self._last_error = None
        return [row for row in parsed if isinstance(row, dict)]


def build_reasoning_provider(
    settings: Settings,
    *,
    client: httpx.AsyncClient | None = None,
    sleep: Callable[[float], Any] | None = None,
) -> ReasoningProvider | None:
    """Rakit ``ReasoningProvider`` bila konfigurasi LLM lengkap; jika tidak, ``None``."""
    if not settings.llm_enabled:
        return None
    return ReasoningProvider(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        model=settings.llm_model,
        timeout=settings.llm_timeout_seconds,
        client=client,
        sleep=sleep,
    )


def build_rule_extraction_provider(
    settings: Settings,
    *,
    client: httpx.AsyncClient | None = None,
    sleep: Callable[[float], Any] | None = None,
) -> LLMRuleExtractionProvider | None:
    """Adaptor ekstraksi aturan berbasis model untuk ``build_checklist``."""
    reasoning = build_reasoning_provider(settings, client=client, sleep=sleep)
    if reasoning is None:
        return None
    return LLMRuleExtractionProvider(reasoning)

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
from typing import Any

import httpx

from app.config import Settings
from app.services.http import DEFAULT_RETRY_DELAYS, UpstreamError, post_json
from app.tools.envelope import PARSE_FAILED, ToolError

logger = logging.getLogger(__name__)

CHAT_COMPLETIONS_PATH = "/chat/completions"
DEFAULT_SERVICE_NAME = "Layanan model AI"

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
        timeout: float = 60.0,
        client: httpx.AsyncClient | None = None,
        sleep: Callable[[float], Any] | None = None,
        retry_delays: Sequence[float] = DEFAULT_RETRY_DELAYS,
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
    ) -> str | None:
        """Kembalikan teks jawaban model, atau ``None`` bila gagal."""
        if not self.available:
            return None
        body: dict[str, Any] = {"model": self._model, "messages": messages}
        if temperature is not None:
            body["temperature"] = temperature
        headers = {"Authorization": f"Bearer {self._api_key}"}
        client = self._client or httpx.AsyncClient()
        try:
            response = await post_json(
                client,
                f"{self._base_url}{CHAT_COMPLETIONS_PATH}",
                json_body=body,
                headers=headers,
                timeout=self._timeout,
                retry_delays=self._retry_delays,
                sleep=self._sleep,
                service_name=DEFAULT_SERVICE_NAME,
            )
        except UpstreamError as error:
            # Hanya kode galat yang dicatat; pesan dan isi tidak pernah ditulis.
            logger.warning("Panggilan model AI gagal: %s", error.code)
            return None
        finally:
            if self._client is None:
                await client.aclose()
        if response.status != 200:
            logger.warning("Panggilan model AI ditolak: status %s", response.status)
            return None
        return _message_content(response.body)

    async def complete_json(
        self,
        prompt: str,
        *,
        system: str | None = None,
    ) -> Any | None:
        """Kirim satu prompt dan kembalikan JSON yang sudah diparse."""
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        content = await self.complete(messages)
        if content is None:
            return None
        return parse_json_content(content)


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

    async def extract_rules(
        self,
        text: str,
        *,
        source_name: str,
    ) -> list[dict[str, Any]]:
        prompt = f"Sumber panduan: {source_name}\n\nTeks panduan:\n{text}"
        parsed = await self._provider.complete_json(
            prompt,
            system=RULE_EXTRACTION_SYSTEM_PROMPT,
        )
        if parsed is None:
            raise ToolError(PARSE_FAILED, "Ekstraksi aturan dengan model gagal.")
        if not isinstance(parsed, list):
            raise ToolError(PARSE_FAILED, "Keluaran model bukan daftar aturan.")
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

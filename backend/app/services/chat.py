"""Keputusan chat Ruang Kerja: balasan agen, tujuan baru, dan aksi run."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.db.models import ChatMessage, ChatRole, Project, Run
from app.services.reasoning import ReasoningProvider

MAX_MESSAGE_CHARS = 2000
MAX_GOAL_CHARS = 1000
MAX_HISTORY_MESSAGES = 20
ALLOWED_ACTIONS = ("none", "start_run", "rerun")

CHAT_SYSTEM_PROMPT = (
    "Anda asisten perencanaan pemeriksaan proposal Telisik. "
    "Balas HANYA satu objek JSON dengan medan: reply (string, bahasa Indonesia, "
    "ringkas, maksimal 600 karakter), goal (string, maksimal 1000 karakter; "
    "tujuan pemeriksaan yang diperbarui), action (salah satu: none, start_run, rerun). "
    "Gunakan action start_run hanya bila pengguna eksplisit meminta memulai pemeriksaan "
    "dan belum ada run. Gunakan action rerun hanya bila pengguna eksplisit meminta "
    "pemeriksaan ulang, verifikasi ulang, atau menyatakan hasil masih kurang lalu minta "
    "agen memeriksa kembali. Selain itu action none. Jangan mengarang hasil pemeriksaan, "
    "jangan memakai kata vonis seperti plagiat atau palsu, dan jangan mengubah berkas."
)


@dataclass(frozen=True)
class ChatDecision:
    reply: str
    goal: str
    action: str


def clean_message(value: str) -> str:
    cleaned = " ".join(value.split())
    if not cleaned:
        raise ValueError("Pesan wajib diisi.")
    return cleaned[:MAX_MESSAGE_CHARS]


def clean_goal(value: Any, fallback: str) -> str:
    if not isinstance(value, str):
        return fallback
    cleaned = " ".join(value.split())
    if not cleaned:
        return fallback
    return cleaned[:MAX_GOAL_CHARS]


def _context_text(
    *,
    project: Project,
    run: Run | None,
    current_goal: str,
    findings: list[dict[str, str]],
) -> str:
    lines = [
        f"Jenis proposal: {project.proposal_type.value}.",
        f"Status proyek: {project.status.value}.",
        f"Tujuan saat ini: {current_goal}.",
        f"Ada run sebelumnya: {'ya' if run is not None else 'tidak'}.",
    ]
    if run is not None:
        lines.append(f"Status run terakhir: {run.status.value}.")
    if findings:
        lines.append("Ringkasan temuan terakhir:")
        lines.extend(
            f"- {item.get('code', '')}: {item.get('title', '')} "
            f"({item.get('severity', '')}, {item.get('status', '')})"
            for item in findings[:20]
        )
    else:
        lines.append("Belum ada temuan.")
    return "\n".join(lines)


def _history_text(history: list[ChatMessage]) -> str:
    if not history:
        return "(belum ada riwayat)"
    return "\n".join(
        f"{'Pengguna' if item.role == ChatRole.USER else 'Agen'}: {item.content}"
        for item in history[-MAX_HISTORY_MESSAGES:]
    )


def parse_decision(
    payload: Any,
    *,
    current_goal: str,
    message: str,
    has_run: bool,
) -> ChatDecision:
    if not isinstance(payload, dict):
        return fallback_decision(
            message=message,
            current_goal=current_goal,
            has_run=has_run,
        )
    reply = payload.get("reply")
    if not isinstance(reply, str) or not reply.strip():
        return fallback_decision(
            message=message,
            current_goal=current_goal,
            has_run=has_run,
        )
    action = payload.get("action")
    if action not in ALLOWED_ACTIONS:
        action = "none"
    if has_run and action == "start_run":
        action = "rerun"
    if not has_run and action == "rerun":
        action = "start_run"
    goal = clean_goal(payload.get("goal"), current_goal)
    return ChatDecision(
        reply=" ".join(reply.split())[:600],
        goal=goal,
        action=str(action),
    )


def fallback_decision(*, message: str, current_goal: str, has_run: bool) -> ChatDecision:
    goal = clean_goal(message, current_goal) if message else current_goal
    if has_run:
        reply = (
            'Mode tanpa model AI: pesan disimpan. Tekan "Mulai Pemeriksaan Ulang" '
            "untuk menjalankan pemeriksaan baru dengan arahan ini."
        )
    else:
        reply = (
            "Mode tanpa model AI: arahan disimpan sebagai tujuan pemeriksaan. "
            'Tekan "Mulai Pemeriksaan" untuk memulai.'
        )
    return ChatDecision(reply=reply, goal=goal, action="none")


async def decide_chat(
    provider: ReasoningProvider | None,
    *,
    project: Project,
    run: Run | None,
    findings: list[dict[str, str]],
    history: list[ChatMessage],
    current_goal: str,
    message: str,
) -> ChatDecision:
    has_run = run is not None
    if provider is None or not getattr(provider, "available", True):
        return fallback_decision(message=message, current_goal=current_goal, has_run=has_run)
    context = _context_text(project=project, run=run, current_goal=current_goal, findings=findings)
    prompt = (
        "Konteks proyek:\n"
        f"{context}\n\n"
        f"Riwayat percakapan:\n{_history_text(history)}\n\n"
        f"Pesan pengguna: {message}"
    )
    try:
        result = await provider.complete_json_result(
            prompt,
            system=CHAT_SYSTEM_PROMPT,
            caller="workspace_chat",
        )
    except Exception:  # noqa: BLE001 - kegagalan provider tidak boleh memutus chat
        return fallback_decision(message=message, current_goal=current_goal, has_run=has_run)
    if not getattr(result, "ok", False):
        return fallback_decision(message=message, current_goal=current_goal, has_run=has_run)
    return parse_decision(
        result.value,
        current_goal=current_goal,
        message=message,
        has_run=has_run,
    )


def chat_message_payload(row: ChatMessage) -> dict[str, Any]:
    from app.services.run_view import to_iso_z

    return {
        "id": str(row.id),
        "role": row.role.value,
        "content": row.content,
        "created_at": to_iso_z(row.created_at),
    }

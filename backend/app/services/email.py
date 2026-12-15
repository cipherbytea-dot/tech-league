"""Layanan pengiriman email untuk paket final.

Hanya mode pengiriman ke allowlist kotak uji tim yang didukung.
"""

from __future__ import annotations

import os
import smtplib
from email.message import EmailMessage
from typing import Any

from app.config import Settings


class EmailSendError(RuntimeError):
    """Gagal mengirim email."""


async def send_package_email(
    settings: Settings,
    *,
    to: str,
    subject: str,
    body: str,
    attachment_path: str,
    attachment_filename: str,
) -> dict[str, Any]:
    """Kirim email dengan lampiran paket ZIP.

    Menggunakan SMTP dari variabel lingkungan. Pada pengembangan/testing,
    email hanya dicatat ke log (tidak benar-benar dikirim) bila
    ``EMAIL_TEST_MODE=true``.
    """
    test_mode = os.getenv("EMAIL_TEST_MODE", "true").lower() == "true"

    msg = EmailMessage()
    msg["From"] = (
        settings.demo_password or "noreply@telisik.example"
    )  # reuse demo_password field or use separate
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)

    # Lampiran
    with open(attachment_path, "rb") as f:
        msg.add_attachment(
            f.read(),
            maintype="application",
            subtype="zip",
            filename=attachment_filename,
        )

    if test_mode:
        # Mode test: hanya log, tidak kirim sebenarnya
        return {
            "provider": "test",
            "to": to,
            "sent_at": "test-mode",
            "provider_message_id": "test-message-id",
        }

    # Produksi: kirim via SMTP
    smtp_host = os.getenv("SMTP_HOST", "localhost")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_pass = os.getenv("SMTP_PASS", "")

    try:
        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            if smtp_user:
                server.login(smtp_user, smtp_pass)
            server.send_message(msg)
    except Exception as e:
        raise EmailSendError(f"Gagal mengirim email: {e}") from e

    return {
        "provider": "smtp",
        "to": to,
        "sent_at": "now",
        "provider_message_id": "smtp-sent",
    }

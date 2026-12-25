"""Normalisasi jenis proposal untuk layanan dan node agen.

Menyeragamkan ``ProposalType`` enum maupun teks menjadi nilai huruf kecil
yang stabil, tanpa menambah ketergantungan pada modul lain.
"""

from __future__ import annotations


def normalize_proposal_type(proposal_type: object | None) -> str | None:
    """Normalkan enum atau teks jenis proposal; nilai kosong menjadi None."""
    if proposal_type is None:
        return None
    value = getattr(proposal_type, "value", proposal_type)
    return str(value).strip().casefold() or None

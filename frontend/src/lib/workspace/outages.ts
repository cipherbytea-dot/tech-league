import type { VerificationAttempt, VerificationSource } from "@/lib/api/types";

import type {
  ReferenceView,
  SourceOutage,
  SourceStatusCard,
} from "./model";
import {
  SOURCE_LABELS,
  SOURCE_ORDER,
  attemptFailureDetail,
} from "./references";

export const OUTAGE_STATUS_NOTE =
  "Status: Menunggu verifikasi ulang · Bukan kesalahan penulis";

export const REFERENCE_CHAIN_LABEL = "Crossref → OpenAlex → DOAJ";

function latestBySource(
  attempts: VerificationAttempt[],
): Map<VerificationSource, VerificationAttempt> {
  const latest = new Map<VerificationSource, VerificationAttempt>();
  for (const attempt of attempts) {
    const current = latest.get(attempt.source);
    if (!current || attempt.created_at >= current.created_at) {
      latest.set(attempt.source, attempt);
    }
  }
  return latest;
}

function failedCard(
  source: VerificationSource,
  attempt: VerificationAttempt | undefined,
): SourceStatusCard | null {
  if (!attempt || attempt.found) {
    return null;
  }
  const failure = attemptFailureDetail(attempt);
  if (!failure) {
    return null;
  }
  return {
    source,
    label: SOURCE_LABELS[source],
    detail: failure.detail,
    tone: failure.tone,
  };
}

/**
 * Gangguan layanan terdeteksi bila ketiga sumber terakhir gagal tanpa
 * satu pun menemukan artikel. Kegagalan sebagian tetap tampil per chip.
 */
export function deriveSourceOutage(
  attempts: VerificationAttempt[],
): SourceOutage | null {
  if (attempts.length === 0) {
    return null;
  }
  const latest = latestBySource(attempts);
  const cards: SourceStatusCard[] = [];
  const stamps: string[] = [];

  for (const source of SOURCE_ORDER) {
    const attempt = latest.get(source);
    const card = failedCard(source, attempt);
    if (!card || !attempt) {
      return null;
    }
    cards.push(card);
    stamps.push(attempt.created_at);
  }

  stamps.sort();
  return {
    failedAt: stamps[stamps.length - 1] ?? null,
    cards,
  };
}

export function outageTableTitle(total: number): string {
  return `Daftar Pustaka (${total} Rujukan dalam Antrean)`;
}

export function outageRowIdentifier(view: ReferenceView): string {
  const reference = view.reference;
  const identifier = reference.doi
    ? `DOI: ${reference.doi}`
    : reference.journal ?? "Tanpa DOI";
  const page =
    view.draftPage === null ? "" : ` · Draf hal. ${view.draftPage}`;
  return `${identifier}${page}`;
}

export function pendingReferenceCount(views: ReferenceView[]): number {
  return views.filter((view) => view.reference.status !== "verified").length;
}

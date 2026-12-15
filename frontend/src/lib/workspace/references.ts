import type {
  Reference,
  ReferenceCounts,
  ReferenceStatus,
  VerificationAttempt,
  VerificationSource,
} from "@/lib/api/types";
import type { StatusTone } from "@/lib/tracking/labels";

import type {
  ComparisonRow,
  ComparisonTone,
  ReferenceView,
  SourceTraceChip,
  SourceTraceState,
  TextBadge,
} from "./model";

export const SOURCE_ORDER: VerificationSource[] = [
  "crossref",
  "openalex",
  "doaj",
];

export const SOURCE_LABELS: Record<VerificationSource, string> = {
  crossref: "Crossref",
  openalex: "OpenAlex",
  doaj: "DOAJ",
};

export const REFERENCE_STATUS_LABELS: Record<ReferenceStatus, string> = {
  verified: "Terverifikasi",
  review: "Perlu Ditinjau",
  problem: "Bermasalah",
};

export const REFERENCE_STATUS_TONES: Record<ReferenceStatus, StatusTone> = {
  verified: "success",
  review: "warning",
  problem: "error",
};

const REFERENCE_PRIORITY: Record<ReferenceStatus, number> = {
  problem: 0,
  review: 1,
  verified: 2,
};

export function sourceName(source: VerificationSource | null): string {
  return source ? SOURCE_LABELS[source] : "Sumber terbuka";
}

export function referenceStatusList(reference: Reference): string {
  const via = reference.verified_via
    ? ` di ${SOURCE_LABELS[reference.verified_via]}`
    : "";
  if (reference.status === "problem") {
    return `Ditarik oleh penerbit${via}`;
  }
  if (reference.status === "review") {
    return reference.metadata_match
      ? "Judul & penulis tidak cocok dengan data DOI"
      : "Belum ditemukan di 3 sumber terbuka";
  }
  return `Cocok${via}${reference.doi ? ` · DOI ${reference.doi}` : ""}`;
}

export function referenceDisplayTitle(reference: Reference): string {
  const title = reference.title?.trim() || reference.raw_text.trim();
  const authors = reference.authors?.trim();
  const year = reference.year;
  if (authors && year !== null) {
    return `${authors} (${year}) — ${title}`;
  }
  if (authors) {
    return `${authors} — ${title}`;
  }
  return title;
}

export function referenceDetailBadge(reference: Reference): TextBadge {
  if (reference.status === "problem") {
    return { label: "Bermasalah · Ditarik Penerbit", tone: "error" };
  }
  if (reference.status === "review") {
    return { label: "Perlu Ditinjau", tone: "warning" };
  }
  return { label: "Terverifikasi", tone: "success" };
}

export function referenceListBadge(reference: Reference): TextBadge {
  return {
    label: REFERENCE_STATUS_LABELS[reference.status],
    tone: REFERENCE_STATUS_TONES[reference.status],
  };
}

export function referenceMetaLabel(view: ReferenceView): string {
  const draft =
    view.draftPage === null ? "" : ` · Draf hal. ${view.draftPage}`;
  return `Daftar Pustaka #${view.number}${draft}`;
}

export function referenceDescription(reference: Reference): string {
  if (reference.status === "problem") {
    return "Artikel ini ditemukan di sumber terbuka, tetapi berstatus sudah ditarik oleh penerbit. Sistem tidak menuduh penulis; sebaiknya diganti dengan rujukan aktif.";
  }
  if (reference.status === "review") {
    return "Metadata artikel ini belum sepenuhnya cocok dengan data sumber terbuka. Status ini indikatif dan perlu ditinjau, bukan tuduhan.";
  }
  return "Metadata artikel cocok dengan data sumber terbuka.";
}

/**
 * Mengubah percobaan yang gagal karena gangguan layanan menjadi teks status.
 * Respons 404/5xx biasa tanpa `error_code` bukan gangguan layanan.
 */
export function attemptFailureDetail(
  attempt: VerificationAttempt,
): { detail: string; tone: ComparisonTone } | null {
  if (attempt.error_code) {
    if (attempt.error_code === "UPSTREAM_RATE_LIMITED" || attempt.error_code === "QUEUE_LIMIT") {
      return { detail: "Batas antrean", tone: "warning" };
    }
    if (attempt.error_code === "UPSTREAM_TIMEOUT") {
      const status = attempt.http_status ?? 504;
      return { detail: `Timeout (${status})`, tone: "error" };
    }
    return { detail: "Tidak merespons", tone: "error" };
  }
  if (attempt.http_status === null) {
    return { detail: "Tidak merespons", tone: "error" };
  }
  if (attempt.http_status >= 500) {
    return attempt.http_status === 504
      ? { detail: "Timeout (504)", tone: "error" }
      : { detail: `Gangguan (${attempt.http_status})`, tone: "error" };
  }
  return null;
}

function isFailedAttempt(attempt: VerificationAttempt): boolean {
  return attemptFailureDetail(attempt) !== null;
}

function latestAttemptsBySource(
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

function chipFromAttempt(
  reference: Reference,
  source: VerificationSource,
  order: number,
  attempt: VerificationAttempt | undefined,
): SourceTraceChip {
  const base = { source, order, label: SOURCE_LABELS[source] };
  if (!attempt) {
    return { ...base, state: "skipped", detail: null, tone: "neutral" };
  }
  if (isFailedAttempt(attempt)) {
    const failure = attemptFailureDetail(attempt);
    return {
      ...base,
      state: "unavailable",
      detail: failure?.detail ?? "Tidak tersedia",
      tone: failure?.tone === "warning" ? "warning" : "error",
    };
  }
  if (!attempt.found) {
    return {
      ...base,
      state: "not_found",
      detail: "Tidak ditemukan",
      tone: "neutral",
    };
  }
  if (reference.status === "problem") {
    return { ...base, state: "retracted", detail: "Ditarik", tone: "error" };
  }
  if (reference.status === "review") {
    return {
      ...base,
      state: "mismatch",
      detail: "Perlu Ditinjau",
      tone: "warning",
    };
  }
  return { ...base, state: "matched", detail: "Cocok", tone: "success" };
}

export function buildSourceTrace(
  reference: Reference,
  attempts: VerificationAttempt[],
): SourceTraceChip[] {
  const latest = latestAttemptsBySource(attempts);
  return SOURCE_ORDER.map((source, index) =>
    chipFromAttempt(reference, source, index + 1, latest.get(source)),
  );
}

const TRACE_STATE_LABELS: Record<SourceTraceState, string> = {
  retracted: "Ditarik",
  matched: "Cocok",
  not_found: "Tidak ditemukan",
  mismatch: "Perlu Ditinjau",
  skipped: "Dilewati",
  unavailable: "Tidak tersedia",
};

export function sourceTraceStateLabel(chip: SourceTraceChip): string {
  return chip.state === "unavailable"
    ? chip.detail ?? TRACE_STATE_LABELS.unavailable
    : TRACE_STATE_LABELS[chip.state];
}

function scoreTone(score: number, threshold: number): ComparisonTone {
  return score >= threshold ? "success" : "error";
}

function formatScore(score: number): string {
  return `${Math.round(score * 100)}%`;
}

function comparisonFromReference(
  reference: Reference,
): { heading: string; rows: ComparisonRow[] } {
  const source =
    reference.verified_via ??
    (reference.status === "problem" ? "crossref" : null);
  if (reference.metadata_match) {
    const match = reference.metadata_match;
    return {
      heading: `Catatan ${sourceName(source)}`,
      rows: [
        {
          label: "Judul",
          draft: reference.title ?? "Tidak tersedia",
          source: `Kecocokan ${formatScore(match.title)}`,
          tone: scoreTone(match.title, 0.9),
        },
        {
          label: "Penulis",
          draft: reference.authors ?? "Tidak tersedia",
          source: `Kecocokan ${formatScore(match.authors)}`,
          tone: scoreTone(match.authors, 0.8),
        },
        {
          label: "Jurnal",
          draft: reference.journal ?? "Tidak tersedia",
          source: `Kecocokan ${formatScore(match.journal)}`,
          tone: scoreTone(match.journal, 0.8),
        },
        {
          label: "Tahun",
          draft:
            reference.year === null ? "Tidak tersedia" : String(reference.year),
          source: match.year_match ? "Cocok" : "Berbeda",
          tone: match.year_match ? "success" : "error",
        },
      ],
    };
  }

  const statusNote =
    reference.retraction_note ??
    (reference.status === "review"
      ? "Perlu Ditinjau · belum ditemukan di sumber terbuka"
      : reference.status === "verified"
        ? `Terverifikasi via ${sourceName(source)}`
        : "Belum ada catatan sumber");
  return {
    heading: `Catatan ${sourceName(source)}`,
    rows: [
      {
        label: "Status",
        draft: "Dikutip di daftar pustaka",
        source: statusNote,
        tone:
          reference.status === "problem"
            ? "error"
            : reference.status === "review"
              ? "warning"
              : "success",
      },
      {
        label: "DOI",
        draft: reference.doi ?? "Tanpa DOI",
        source: reference.verified_via
          ? `Cocok (${sourceName(reference.verified_via)})`
          : "Belum terverifikasi",
        tone: reference.verified_via ? "success" : "neutral",
      },
    ],
  };
}

export function referenceViewFromReference(
  reference: Reference,
  number: number,
): ReferenceView {
  const comparison = comparisonFromReference(reference);
  return {
    reference,
    number,
    draftPage: null,
    listSubtitle: referenceStatusList(reference),
    description: referenceDescription(reference),
    comparisonHeading: comparison.heading,
    comparisonRows: comparison.rows,
    replacement: null,
  };
}

export function referenceViewsFromReferences(
  references: Reference[],
): ReferenceView[] {
  return references.map((reference, index) =>
    referenceViewFromReference(reference, index + 1),
  );
}

export function orderReferenceViewsForReview(
  views: ReferenceView[],
): ReferenceView[] {
  return views
    .map((view, index) => ({ view, index }))
    .sort((left, right) => {
      const priority =
        REFERENCE_PRIORITY[left.view.reference.status] -
        REFERENCE_PRIORITY[right.view.reference.status];
      return priority !== 0 ? priority : left.index - right.index;
    })
    .map((entry) => entry.view);
}

export function countsFromViews(views: ReferenceView[]): ReferenceCounts {
  const counts: ReferenceCounts = {
    verified: 0,
    review: 0,
    problem: 0,
    total: views.length,
  };
  for (const view of views) {
    counts[view.reference.status] += 1;
  }
  return counts;
}

export function referenceSummaryLine(counts: ReferenceCounts): string {
  return [
    `${counts.verified} Terverifikasi`,
    `${counts.review} Perlu Ditinjau`,
    `${counts.problem} Bermasalah`,
  ].join(" · ");
}

export function referenceListFooter(
  visibleCount: number,
  counts: ReferenceCounts,
): string {
  if (counts.total === 0) {
    return "";
  }
  if (visibleCount >= counts.total) {
    return `Menampilkan ${counts.total} dari ${counts.total} entri`;
  }
  const remaining = counts.total - visibleCount;
  const nonVerified = counts.problem + counts.review;
  const remainingAllVerified =
    visibleCount >= nonVerified && remaining <= counts.verified;
  const tail = remainingAllVerified
    ? `${remaining} entri lainnya Terverifikasi`
    : `${remaining} entri lainnya`;
  return `Menampilkan ${visibleCount} dari ${counts.total} entri · ${tail}`;
}

export function formatReferencePage(page: number): string {
  return `Draf hal. ${page}`;
}

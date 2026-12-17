import type {
  Confidence,
  RevisionChange,
  RevisionDiff,
} from "@/lib/api/types";

export interface CompareChangeView {
  id: string;
  title: string;
  location: string;
  before: string;
  after: string;
  confidence: Confidence;
  confidenceLabel: string;
}

const ELEMENT_LABELS: Record<string, string> = {
  total_anggaran: "Penyesuaian Total Anggaran",
  referensi_7: "Penggantian Rujukan Nomor 7",
  spasi_baris: "Penyesuaian Spasi Baris Badan Teks",
  margin_kiri: "Penyesuaian Margin Halaman",
  margin_kanan: "Penyesuaian Margin Halaman",
  font_family: "Penyesuaian Huruf Naskah",
  font_size: "Penyesuaian Ukuran Huruf",
};

const CONFIDENCE_LABELS: Record<Confidence, string> = {
  pasti: "Hitung pasti",
  perkiraan: "Perkiraan PDF",
  model: "Perkiraan model",
};

function elementLabel(element: string): string {
  return (
    ELEMENT_LABELS[element] ??
    element.replaceAll("_", " ").replace(/^./, (letter) => letter.toUpperCase())
  );
}

function locationLabel(locator: Record<string, unknown> | null): string {
  if (!locator || typeof locator.section !== "number") {
    return "Bagian naskah";
  }
  return `Bagian ${locator.section + 1}`;
}

export function compareChangeView(
  change: RevisionChange,
  index: number,
): CompareChangeView {
  return {
    after: change.after,
    before: change.before,
    confidence: change.confidence,
    confidenceLabel: CONFIDENCE_LABELS[change.confidence],
    id: `${change.finding_id}-${change.element}-${index}`,
    location: locationLabel(change.locator),
    title: elementLabel(change.element),
  };
}

export function compareSummaryText(diff: RevisionDiff): string {
  return `${diff.summary.changed} perubahan · ${diff.summary.skipped} dilewati · ${diff.summary.warnings} peringatan`;
}

import type { RevisionDiff, RevisionDiffChange } from "@/lib/api/types";

import { humanizeCode } from "./format";
import type { ComparisonView, VersionChange } from "./model";

const ELEMENT_TITLES: Record<string, string> = {
  font: "Penyesuaian Huruf Naskah",
  font_family: "Penyesuaian Jenis Huruf Naskah",
  font_size: "Penyesuaian Ukuran Huruf Naskah",
  line_spacing: "Penyesuaian Spasi Baris Badan Teks",
  margin_atas: "Penyesuaian Margin Atas",
  margin_bawah: "Penyesuaian Margin Bawah",
  margin_kiri: "Penyesuaian Margin Kiri",
  margin_kanan: "Penyesuaian Margin Kanan",
  cite_style: "Penyesuaian Gaya Sitasi",
  citation_style: "Penyesuaian Gaya Sitasi",
  spasi_baris: "Penyesuaian Spasi Baris Badan Teks",
};

const CONFIDENCE_LABELS: Record<string, string> = {
  model: "Perkiraan model",
  pasti: "Pasti",
  perkiraan: "Perkiraan",
};

export function elementTitle(element: string): string {
  return ELEMENT_TITLES[element.toLowerCase()] ?? `Perubahan ${humanizeCode(element)}`;
}

function elementMeta(change: RevisionDiffChange): string {
  const confidence = CONFIDENCE_LABELS[change.confidence] ?? "Perincian server";
  return `Perubahan ${humanizeCode(change.element)} · Keyakinan ${confidence}`;
}

export function changeFromDiff(
  change: RevisionDiffChange,
  baseLabel: string,
  outputLabel: string,
  index: number,
): VersionChange {
  const afterText = change.after?.trim();
  return {
    afterLabel: `Baru (${outputLabel})`,
    afterText: afterText || "Nilai baru belum dicatat server.",
    beforeLabel: `Lama (${baseLabel})`,
    beforeText: change.before?.trim() || "Nilai lama belum dicatat server.",
    id: `${change.finding_id || "diff"}-${index}`,
    meta: elementMeta(change),
    statusLabel: afterText ? "Selesai" : "Tidak berubah",
    statusTone: afterText ? "success" : "neutral",
    title: elementTitle(change.element),
  };
}

/** Mengubah respons `GET /revisions/{id}/diff` menjadi layar perbandingan. */
export function comparisonFromDiff(diff: RevisionDiff): ComparisonView {
  const baseVersion = diff.base.version_label.trim() || "versi asal";
  const outputVersion = diff.output.version_label.trim() || "versi akhir";
  const changes = diff.changes.map((change, index) =>
    changeFromDiff(change, baseVersion, outputVersion, index),
  );
  return {
    available: true,
    baseDateLabel: "",
    baseTitle: diff.base.filename,
    baseVersion,
    changes,
    key: `${baseVersion}-${outputVersion}`,
    notice: null,
    outputDateLabel: "",
    outputTitle: diff.output.filename,
    outputVersion,
    summaryLabel:
      changes.length > 0
        ? `${changes.length} perubahan tercatat`
        : "Tidak ada perubahan tercatat",
  };
}

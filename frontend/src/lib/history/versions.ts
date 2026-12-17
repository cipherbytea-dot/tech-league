import { humanizeCode, versionNumber } from "./format";
import type { ComparisonView, HistoryVersion, VersionChange } from "./model";

const CODE_LABELS: Record<string, string> = {
  ANGGARAN_MELEBIHI_BATAS: "Batas anggaran",
  DURASI_TIDAK_KONSISTEN: "Durasi penelitian",
  ISTILAH_ASING: "Istilah asing",
  MARGIN_KIRI_MIN: "Margin kiri",
  MARGIN_ATAS_MIN: "Margin atas",
  MARGIN_BAWAH_MIN: "Margin bawah",
  MARGIN_KANAN_MIN: "Margin kanan",
  PENGESAHAN_HILANG: "Halaman pengesahan",
  REFERENSI_BELUM_TERVERIFIKASI: "Rujukan belum terverifikasi",
  REFERENSI_DITARIK: "Rujukan ditarik penerbit",
  SITASI_PUSTAKA_TAK_DIKUTIP: "Sitasi pustaka tak dikutip",
  SPASI_BARIS: "Spasi baris",
  UKURAN_HURUF: "Ukuran huruf",
};

const COMPARE_KEY_PATTERN = /^v([1-9][0-9]*)-v([1-9][0-9]*)$/;

export function codeLabel(code: string): string {
  return CODE_LABELS[code] ?? humanizeCode(code);
}

/** Urutkan versi dari terlama ke terbaru tanpa mengubah masukan. */
export function sortVersionsAscending(versions: HistoryVersion[]): HistoryVersion[] {
  return versions
    .slice()
    .sort((left, right) => versionNumber(left.version) - versionNumber(right.version));
}

export function compareKeyFor(baseVersion: string, outputVersion: string): string {
  return `${baseVersion}-${outputVersion}`;
}

export function parseCompareKey(
  key: string | null | undefined,
): { base: string; output: string } | null {
  const match = (key ?? "").trim().match(COMPARE_KEY_PATTERN);
  if (!match) {
    return null;
  }
  const baseNumber = Number(match[1]);
  const outputNumber = Number(match[2]);
  if (outputNumber <= baseNumber) {
    return null;
  }
  return { base: `v${baseNumber}`, output: `v${outputNumber}` };
}

/** Pasangan versi bersebelahan, terbaru lebih dulu, untuk tombol Bandingkan. */
export function compareOptionsFor(
  versions: HistoryVersion[],
): Array<{ key: string; label: string }> {
  const ascending = sortVersionsAscending(versions);
  const options: Array<{ key: string; label: string }> = [];
  for (let index = ascending.length - 1; index > 0; index -= 1) {
    const base = ascending[index - 1];
    const output = ascending[index];
    if (!base || !output) {
      continue;
    }
    options.push({
      key: compareKeyFor(base.version, output.version),
      label: `${base.version} → ${output.version}`,
    });
  }
  return options;
}

export function adjacentCompareKey(versions: HistoryVersion[]): string | null {
  return compareOptionsFor(versions)[0]?.key ?? null;
}

export function resolveComparison(
  comparisons: Record<string, ComparisonView>,
  requestedKey: string | null,
  versions: HistoryVersion[],
): ComparisonView | null {
  if (requestedKey && comparisons[requestedKey]) {
    return comparisons[requestedKey] ?? null;
  }
  const fallback = adjacentCompareKey(versions);
  return fallback ? comparisons[fallback] ?? null : null;
}

export function progressSummary(version: HistoryVersion): string {
  const openTotal = version.findingCodes.length;
  const fixedTotal = version.fixedCodes.length;
  const progressText =
    fixedTotal > 0
      ? `${fixedTotal} kode temuan sudah hilang`
      : openTotal > 0
        ? `${openTotal} kode temuan tercatat`
        : "Tidak ada kode temuan tercatat";
  return progressText;
}

/** Perbandingan jujur dari kode yang hilang bila diff rinci belum tersedia. */
export function comparisonFromMissingCodes(
  baseVersion: HistoryVersion,
  outputVersion: HistoryVersion,
): ComparisonView {
  const baseLabel = `Lama (${baseVersion.version})`;
  const outputLabel = `Baru (${outputVersion.version})`;
  const changes: VersionChange[] = outputVersion.fixedCodes.map((code, index) => ({
    afterLabel: outputLabel,
    afterText: `Kode ${codeLabel(code)} tidak muncul lagi pada ${outputVersion.version}.`,
    beforeLabel: baseLabel,
    beforeText: `Kode ${codeLabel(code)} muncul pada ${baseVersion.version}.`,
    id: `fallback-${outputVersion.version}-${code}-${index}`,
    meta: `Linimasa run · Berdasarkan findings.code`,
    statusLabel: "Selesai",
    statusTone: "success",
    title: codeLabel(code),
  }));
  const available = changes.length > 0;
  return {
    available,
    baseDateLabel: baseVersion.dateLabel,
    baseTitle: baseVersion.title,
    baseVersion: baseVersion.version,
    changes,
    key: compareKeyFor(baseVersion.version, outputVersion.version),
    notice: available
      ? "Rincian diff lengkap belum tersedia dari server; perbandingan diturunkan dari kode temuan yang hilang pada linimasa run."
      : "Rincian diff lengkap belum tersedia dari server dan tidak ada kode temuan yang hilang pada run ini.",
    outputDateLabel: outputVersion.dateLabel,
    outputTitle: outputVersion.title,
    outputVersion: outputVersion.version,
    summaryLabel: `${changes.length} kode temuan hilang`,
  };
}

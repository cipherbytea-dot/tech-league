const WIB_OFFSET_MS = 7 * 60 * 60 * 1000;
const MONTH_LABELS = [
  "Jan",
  "Feb",
  "Mar",
  "Apr",
  "Mei",
  "Jun",
  "Jul",
  "Agu",
  "Sep",
  "Okt",
  "Nov",
  "Des",
];

function pad(value: number): string {
  return String(value).padStart(2, "0");
}

/** Format waktu WIB deterministik untuk label persetujuan dan riwayat. */
export function formatWibDateTime(iso: string | null | undefined): string {
  if (!iso) {
    return "—";
  }
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) {
    return "—";
  }
  const wib = new Date(date.getTime() + WIB_OFFSET_MS);
  const month = MONTH_LABELS[wib.getUTCMonth()] ?? "";
  return `${wib.getUTCDate()} ${month} ${wib.getUTCFullYear()}, ${pad(wib.getUTCHours())}.${pad(wib.getUTCMinutes())} WIB`;
}

/** Mengambil jam singkat dari label WIB, mis. "19.22 WIB". */
export function shortWibClock(label: string | null | undefined): string | null {
  if (!label || !label.endsWith(" WIB")) {
    return null;
  }
  const parts = label.split(",");
  const clock = parts[parts.length - 1]?.trim();
  return clock && clock !== label ? clock : label;
}

/** Ukuran berkas ringkas dengan pembulatan KB/MB. */
export function formatFileSize(bytes: number | null | undefined): string {
  if (bytes === null || bytes === undefined || !Number.isFinite(bytes) || bytes <= 0) {
    return "0 B";
  }
  if (bytes < 1024) {
    return `${Math.round(bytes)} B`;
  }
  const kilobytes = bytes / 1024;
  if (kilobytes < 1024) {
    return `${Math.max(1, Math.round(kilobytes))} KB`;
  }
  return `${(kilobytes / 1024).toFixed(1)} MB`;
}

export function normalizeDraftVersion(label: string | null | undefined): string {
  const match = (label ?? "").trim().match(/^v([1-9][0-9]*)$/i);
  return match ? `v${match[1]}` : "v1";
}

export function nextVersionOf(current: string | null | undefined): string {
  const normalized = normalizeDraftVersion(current);
  const number = Number(normalized.slice(1));
  return `v${number + 1}`;
}

export function versionFormatLabel(
  format: "docx" | "pdf" | null,
): string {
  if (format === "docx") {
    return "Word (ukuran pasti)";
  }
  if (format === "pdf") {
    return "PDF (perkiraan)";
  }
  return "Format belum terdeteksi";
}

export function versionChipText(
  draftVersion: string,
  nextVersion: string,
  format: "docx" | "pdf" | null,
): string {
  return `${draftVersion} → ${nextVersion} · ${versionFormatLabel(format)}`;
}

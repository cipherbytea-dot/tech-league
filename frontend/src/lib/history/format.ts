import { formatFileSize, formatWibDateTime } from "@/lib/approvals/format";

import type { RetentionView } from "./model";

export { formatFileSize, formatWibDateTime };

const DAY_MS = 24 * 60 * 60 * 1000;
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

/** Tanggal WIB tanpa jam, mis. "19 Des 2026". */
export function formatWibDate(iso: string | null | undefined): string {
  if (!iso) {
    return "—";
  }
  const parsed = Date.parse(iso);
  if (Number.isNaN(parsed)) {
    return "—";
  }
  const wib = new Date(parsed + WIB_OFFSET_MS);
  const month = MONTH_LABELS[wib.getUTCMonth()] ?? "";
  return `${wib.getUTCDate()} ${month} ${wib.getUTCFullYear()}`;
}

/** Jam singkat WIB dari ISO, mis. "19.22 WIB". */
export function formatWibShortClock(iso: string | null | undefined): string {
  if (!iso) {
    return "—";
  }
  const parsed = Date.parse(iso);
  if (Number.isNaN(parsed)) {
    return "—";
  }
  const wib = new Date(parsed + WIB_OFFSET_MS);
  return `${pad(wib.getUTCHours())}.${pad(wib.getUTCMinutes())} WIB`;
}

/** Hitung hari tersisa dan label retensi; waktu acuan selalu diberikan pemanggil. */
export function retentionFrom(
  expiresAt: string | null,
  consentAt: string | null,
  now: string,
): RetentionView {
  const expiresMs = expiresAt ? Date.parse(expiresAt) : Number.NaN;
  if (!expiresAt || Number.isNaN(expiresMs)) {
    return {
      consentAt,
      daysLeft: null,
      detail: "Belum ada jadwal penghapusan otomatis.",
      expiresAt: null,
      label: "Masa simpan belum tercatat",
      savedLabel: "Masa simpan belum tercatat",
      windowDays: null,
    };
  }
  const nowMs = Date.parse(now);
  const safeNow = Number.isNaN(nowMs) ? expiresMs : nowMs;
  const daysLeft = Math.max(0, Math.floor((expiresMs - safeNow) / DAY_MS));
  const consentMs = consentAt ? Date.parse(consentAt) : Number.NaN;
  const windowDays =
    Number.isNaN(consentMs) || expiresMs <= consentMs
      ? null
      : Math.round((expiresMs - consentMs) / DAY_MS);
  return {
    consentAt,
    daysLeft,
    detail: `Dihapus otomatis pada ${formatWibDate(expiresAt)}`,
    expiresAt,
    label:
      daysLeft > 0 ? `${daysLeft} hari tersisa` : "Masa simpan telah berakhir",
    savedLabel:
      windowDays !== null
        ? `Disimpan ${windowDays} hari`
        : "Masa simpan belum tercatat",
    windowDays,
  };
}

export function versionNumber(label: string | null | undefined): number {
  const match = (label ?? "").trim().match(/^v([1-9][0-9]*)$/i);
  return match ? Number(match[1]) : 0;
}

export function formatVersionNumber(value: number): string {
  return `v${value}`;
}

export function joinVersionLabels(versions: string[]): string {
  if (versions.length === 0) {
    return "belum ada versi";
  }
  if (versions.length === 1) {
    return versions[0] ?? "v1";
  }
  if (versions.length === 2) {
    return `${versions[0]} dan ${versions[1]}`;
  }
  return `${versions.slice(0, -1).join(", ")}, dan ${versions[versions.length - 1]}`;
}

export function humanizeCode(code: string): string {
  const words = code.replace(/_/g, " ").toLowerCase().trim();
  if (!words) {
    return "temuan";
  }
  return words.charAt(0).toUpperCase() + words.slice(1);
}

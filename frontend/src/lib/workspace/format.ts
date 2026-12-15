const WIB_OFFSET_MS = 7 * 60 * 60 * 1000;

function padTwo(value: number): string {
  return String(value).padStart(2, "0");
}

/** Jam WIB ringkas untuk cap waktu bukti, mis. "20.07 WIB". */
export function formatWibClock(iso: string | null): string {
  if (!iso) {
    return "waktu tidak diketahui";
  }
  const parsed = Date.parse(iso);
  if (Number.isNaN(parsed)) {
    return "waktu tidak diketahui";
  }
  const shifted = new Date(parsed + WIB_OFFSET_MS);
  const hours = padTwo(shifted.getUTCHours());
  const minutes = padTwo(shifted.getUTCMinutes());
  return `${hours}.${minutes} WIB`;
}

/** Angka desimal gaya Indonesia tanpa nol pecahan yang tidak perlu. */
export function formatMeasuredNumber(value: number): string {
  if (!Number.isFinite(value)) {
    return "tidak tersedia";
  }
  if (Number.isInteger(value)) {
    return String(value);
  }
  return value
    .toFixed(2)
    .replace(/0+$/u, "")
    .replace(/\.$/u, "")
    .replace(".", ",");
}

const WIB = "Asia/Jakarta";
const DAY_MS = 24 * 60 * 60 * 1000;

const dateFormatter = new Intl.DateTimeFormat("id-ID", {
  day: "2-digit",
  month: "short",
  year: "numeric",
  timeZone: WIB,
});

const timeFormatter = new Intl.DateTimeFormat("id-ID", {
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
  timeZone: WIB,
});

function parseDate(value: string): Date | null {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? null : date;
}

export function formatDateWib(value: string | null): string {
  if (!value) {
    return "Tanggal tidak tersedia";
  }
  const date = parseDate(value);
  return date ? dateFormatter.format(date) : "Tanggal tidak tersedia";
}

export function formatDateTimeWib(value: string | null): string {
  if (!value) {
    return "Waktu tidak tersedia";
  }
  const date = parseDate(value);
  return date
    ? `${dateFormatter.format(date)}, ${timeFormatter.format(date).replace(":", ".")} WIB`
    : "Waktu tidak tersedia";
}

export function retentionDays(
  expiresAt: string | null,
  now = new Date(),
): number | null {
  const expiry = expiresAt ? parseDate(expiresAt) : null;
  if (!expiry) {
    return null;
  }
  return Math.max(0, Math.ceil((expiry.getTime() - now.getTime()) / DAY_MS));
}

export function formatBytes(sizeBytes: number): string {
  if (sizeBytes < 1024) {
    return `${sizeBytes} B`;
  }
  if (sizeBytes < 1024 * 1024) {
    return `${(sizeBytes / 1024).toFixed(1)} KB`;
  }
  return `${(sizeBytes / (1024 * 1024)).toFixed(1)} MB`;
}

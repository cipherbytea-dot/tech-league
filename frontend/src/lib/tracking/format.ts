const WIB_TIME = new Intl.DateTimeFormat("en-GB", {
  hour: "2-digit",
  hour12: false,
  minute: "2-digit",
  second: "2-digit",
  timeZone: "Asia/Jakarta",
});

function pad(value: number): string {
  return String(value).padStart(2, "0");
}

export function formatWibTime(value: string): string {
  if (!value) {
    return "—";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "—";
  }
  return WIB_TIME.format(date);
}

export function formatDurationMs(value: number | null): string {
  if (value === null || value < 0) {
    return "—";
  }
  if (value < 1000) {
    return `${Math.round(value)} ms`;
  }

  const totalSeconds = Math.round(value / 1000);
  const seconds = totalSeconds % 60;
  const minutes = Math.floor(totalSeconds / 60) % 60;
  const hours = Math.floor(totalSeconds / 3600);

  if (hours > 0) {
    return `${pad(hours)}:${pad(minutes)}:${pad(seconds)}`;
  }
  return `${pad(minutes)}:${pad(seconds)}`;
}

export function formatPercent(done: number, total: number): number {
  if (total <= 0) {
    return 0;
  }
  return Math.round((done / total) * 100);
}

export function formatToolDuration(value: number | null): string | null {
  if (value === null || value < 0) {
    return null;
  }
  if (value < 1000) {
    return `${Math.round(value)} ms`;
  }
  return `${(value / 1000).toFixed(1)} dtk`;
}

export function formatDeadline(daysRemaining: number): string {
  if (daysRemaining > 0) {
    return `Batas waktu: ${daysRemaining} hari lagi`;
  }
  if (daysRemaining === 0) {
    return "Batas waktu: hari ini";
  }
  return `Tenggat terlewat ${Math.abs(daysRemaining)} hari`;
}

export function deadlineTone(
  daysRemaining: number,
): "neutral" | "warning" | "error" {
  if (daysRemaining <= 14) {
    return "error";
  }
  return "neutral";
}

export function formatEta(seconds: number | null): string | null {
  if (seconds === null || seconds < 0) {
    return null;
  }
  if (seconds < 60) {
    return `~${Math.max(1, Math.round(seconds))} detik`;
  }
  const minutes = Math.round(seconds / 60);
  return `~${minutes} menit`;
}

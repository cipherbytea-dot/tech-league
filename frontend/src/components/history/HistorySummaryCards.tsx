import {
  IconCheckCircle,
  IconClock,
  IconProgress,
} from "@/components/icons";
import { formatDateWib, formatDateTimeWib } from "@/lib/history/format";
import type { HistorySummary } from "@/lib/history/summary";

interface HistorySummaryCardsProps {
  summary: HistorySummary;
  retentionLabel: string;
}

interface SummaryCardProps {
  label: string;
  value: string;
  detail: string;
  icon: React.ReactNode;
}

function SummaryCard({ label, value, detail, icon }: SummaryCardProps) {
  return (
    <article className="card-surface p-gutter-md">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-label-md text-on-surface-variant">{label}</p>
          <p className="mt-2 break-words font-serif text-title-lg tabular-nums text-on-surface">
            {value}
          </p>
          <p className="mt-1 break-words text-body-sm text-on-surface-variant">
            {detail}
          </p>
        </div>
        <span className="shrink-0 text-primary" aria-hidden="true">
          {icon}
        </span>
      </div>
    </article>
  );
}

export function HistorySummaryCards({
  summary,
  retentionLabel,
}: HistorySummaryCardsProps) {
  const finalRun = summary.finalRun;
  const version = finalRun
    ? `${finalRun.version_label ?? "Tanpa label"} · Final`
    : "Belum ada";
  const finalDetail =
    finalRun === null
      ? "Belum ada berkas final"
      : summary.finalApproverName
        ? `Disahkan ${summary.finalApproverName} · ${formatDateWib(summary.finalApprovedAt)}`
        : finalRun.filename ?? "Berkas final tersedia";
  const monitoringValue = `${summary.activeMonitoring} / ${summary.totalMonitoring} Aktif`;

  return (
    <section
      aria-label="Ringkasan riwayat"
      className="grid grid-cols-1 gap-gutter-md sm:grid-cols-3"
    >
      <SummaryCard
        detail={finalDetail}
        icon={<IconCheckCircle className="size-5" />}
        label="Versi terakhir"
        value={version}
      />
      <SummaryCard
        detail={`Cek berkala terakhir: ${formatDateTimeWib(summary.latestMonitoringAt)}`}
        icon={<IconProgress className="size-5" />}
        label="Pemantauan pustaka"
        value={monitoringValue}
      />
      <SummaryCard
        detail="Data proyek dihapus otomatis setelah masa simpan"
        icon={<IconClock className="size-5" />}
        label="Masa simpan data"
        value={retentionLabel}
      />
    </section>
  );
}

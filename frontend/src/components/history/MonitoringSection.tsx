import { Pagination } from "@/components/common/Pagination";
import { IconBell, IconRefresh } from "@/components/icons";
import type { MonitoringAlertItem } from "@/lib/api/types";
import type { MonitoringReferenceRow } from "@/lib/history/monitoring";
import { usePagination } from "@/lib/usePagination";

import { MonitoringCards } from "./MonitoringCards";
import { MonitoringTable } from "./MonitoringTable";

interface MonitoringSectionProps {
  rows: MonitoringReferenceRow[];
  alerts: MonitoringAlertItem[];
  canRun: boolean;
  canAcknowledge: boolean;
  pending: string | null;
  onRun: () => void;
  onAcknowledge: (alertId: string) => void;
}

function MonitoringAlerts({
  alerts,
  canAcknowledge,
  pending,
  onAcknowledge,
}: Pick<
  MonitoringSectionProps,
  "alerts" | "canAcknowledge" | "pending" | "onAcknowledge"
>) {
  if (alerts.length === 0) {
    return null;
  }
  return (
    <div className="mt-gutter-md space-y-2">
      {alerts.map((alert) => (
        <div
          className="flex flex-col gap-3 rounded-md border border-error bg-error-container/40 p-3 sm:flex-row sm:items-center sm:justify-between"
          key={alert.id}
        >
          <p className="flex items-start gap-2 text-body-sm text-on-error-container">
            <IconBell className="mt-0.5 size-4 shrink-0" />
            <span>{alert.message}</span>
          </p>
          {canAcknowledge && !alert.acknowledged_at ? (
            <button
              className="shrink-0 rounded-full border border-error px-3 py-1 text-label-md text-error disabled:opacity-50"
              disabled={pending !== null}
              onClick={() => onAcknowledge(alert.id)}
              type="button"
            >
              Akui peringatan
            </button>
          ) : null}
        </div>
      ))}
    </div>
  );
}

export function MonitoringSection({
  rows,
  alerts,
  canRun,
  canAcknowledge,
  pending,
  onRun,
  onAcknowledge,
}: MonitoringSectionProps) {
  const rowsKey = rows.map((row) => row.job.reference_id).join("|");
  const pager = usePagination(rows, rowsKey);

  return (
    <section aria-labelledby="monitoring-title">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2
            className="font-serif text-headline-md text-on-surface"
            id="monitoring-title"
          >
            Pemantauan Pustaka Setelah Dikirim
          </h2>
          <p className="mt-1 max-w-3xl text-body-sm text-on-surface-variant">
            Telisik memeriksa status rujukan secara berkala. Hasil pemeriksaan bersifat indikatif.
          </p>
        </div>
        {canRun ? (
          <button
            className="inline-flex items-center gap-2 rounded-full border border-outline bg-surface-container-lowest px-4 py-1.5 text-label-md text-primary hover:bg-surface-container-low disabled:opacity-50"
            disabled={pending !== null}
            onClick={onRun}
            type="button"
          >
            <IconRefresh className="size-4" />
            {pending === "monitoring" ? "Memeriksa…" : "Cek Ulang Sekarang"}
          </button>
        ) : null}
      </div>
      <MonitoringAlerts
        alerts={alerts}
        canAcknowledge={canAcknowledge}
        onAcknowledge={onAcknowledge}
        pending={pending}
      />
      <MonitoringTable rows={pager.items} />
      <MonitoringCards rows={pager.items} />
      <Pagination
        end={pager.end}
        label="Paginasi pemantauan pustaka"
        onPageChange={pager.setPage}
        page={pager.page}
        pageCount={pager.pageCount}
        start={pager.start}
        total={pager.total}
      />
    </section>
  );
}

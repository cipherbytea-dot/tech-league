import { IconRefresh } from "@/components/icons";
import type { MonitoringView } from "@/lib/history/model";

import { MonitoringAlerts } from "./MonitoringAlerts";
import { MonitoringTable } from "./MonitoringTable";

interface MonitoringSectionProps {
  monitoring: MonitoringView;
  running: boolean;
  acknowledging: boolean;
  onRunNow: () => void;
  onAcknowledge: (alertId: string) => void;
}

export function MonitoringSection({
  monitoring,
  running,
  acknowledging,
  onRunNow,
  onAcknowledge,
}: MonitoringSectionProps) {
  return (
    <section className="mt-gutter-xl">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0">
          <h2 className="font-serif text-headline-sm">
            Pemantauan Pustaka Setelah Dikirim
          </h2>
          <p className="mt-1 max-w-[760px] text-body-sm text-on-surface-variant">
            Telisik memeriksa ulang daftar pustaka secara berkala di Crossref,
            OpenAlex, dan DOAJ agar Anda tanggapi lebih awal bila artikel
            ditarik penerbit.
          </p>
        </div>
        <button
          className="inline-flex shrink-0 items-center justify-center gap-2 self-start rounded-full border border-outline-variant px-4 py-2 text-label-md text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low disabled:cursor-not-allowed disabled:opacity-60 sm:self-auto"
          disabled={!monitoring.canRunNow || running}
          onClick={onRunNow}
          type="button"
        >
          <IconRefresh className={`size-4 ${running ? "animate-spin" : ""}`} />
          {running ? "Memeriksa..." : "Cek Ulang Sekarang"}
        </button>
      </div>
      {monitoring.notice ? (
        <p className="mt-gutter-md rounded-md border border-outline-variant bg-surface-container-low px-gutter-md py-3 text-body-sm text-on-surface-variant">
          {monitoring.notice}
        </p>
      ) : null}
      <MonitoringAlerts
        acknowledging={acknowledging}
        alerts={monitoring.alerts}
        onAcknowledge={onAcknowledge}
      />
      <MonitoringTable
        emptyMessage={
          monitoring.available
            ? "Belum ada rujukan yang dijadwalkan untuk dipantau."
            : monitoring.notice
        }
        rows={monitoring.rows}
      />
    </section>
  );
}

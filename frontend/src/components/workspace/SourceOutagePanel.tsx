import { IconAlertCircle } from "@/components/icons";
import { formatWibClock } from "@/lib/workspace/format";
import type { SourceOutage } from "@/lib/workspace/model";

import { TONE_TEXT } from "./tone";

interface SourceOutagePanelProps {
  outage: SourceOutage;
  totalCount: number;
}

export function SourceOutagePanel({
  outage,
  totalCount,
}: SourceOutagePanelProps) {
  return (
    <section
      className="rounded-md border border-warning bg-warning-container p-gutter-md text-on-warning-container sm:p-gutter-lg"
      role="status"
    >
      <div className="flex flex-col gap-1 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex items-start gap-2">
          <IconAlertCircle className="mt-1 size-5 shrink-0" />
          <h2 className="font-serif text-title-lg">
            Layanan Verifikasi Pustaka Sedang Tidak Terjangkau
          </h2>
        </div>
        <span className="shrink-0 font-mono text-mono-sm">
          Gagal pukul {formatWibClock(outage.failedAt)}
        </span>
      </div>
      <p className="mt-gutter-sm max-w-3xl text-body-md">
        Koneksi ke basis data pustaka eksternal mengalami gangguan sementara.
        Pemeriksaan format dan anggaran naskah Anda tetap selesai dan aman,
        sementara {totalCount} rujukan menunggu dicek ulang.
      </p>
      <div className="mt-gutter-md grid gap-gutter-sm md:grid-cols-3">
        {outage.cards.map((card) => (
          <div
            className="flex items-center justify-between gap-3 rounded-sm border border-outline-variant bg-surface-container-lowest px-3 py-2"
            key={card.source}
          >
            <span className="text-label-sm text-on-surface">{card.label}</span>
            <span
              className={`font-mono text-mono-sm ${TONE_TEXT[card.tone]}`}
            >
              {card.detail}
            </span>
          </div>
        ))}
      </div>
    </section>
  );
}

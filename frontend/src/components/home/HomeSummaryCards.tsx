import { IconAlert, IconClock, IconShield } from "@/components/icons";
import type { ProjectSummary } from "@/lib/home/summary";
import { deadlineCountdown, deadlineDate } from "@/lib/home/summary";

interface HomeSummaryCardsProps {
  summary: ProjectSummary;
}

export function HomeSummaryCards({ summary }: HomeSummaryCardsProps) {
  const nearest = summary.nearestDeadline;
  const hasPenggugur = summary.openPenggugur > 0;

  return (
    <div className="grid gap-gutter-md lg:grid-cols-3">
      <article className="card-surface p-gutter-lg">
        <div className="flex items-start justify-between gap-gutter-sm">
          <p className="text-label-md text-on-surface-variant">
            Batas Waktu Terdekat
          </p>
          <IconClock className="size-5 shrink-0 text-on-surface-variant" />
        </div>
        <p className="mt-gutter-sm font-serif text-[32px] font-bold leading-10 tabular-nums">
          {nearest ? deadlineCountdown(nearest.days_remaining_wib) : "—"}
        </p>
        <p className="mt-1 text-body-sm text-on-surface-variant">
          {nearest
            ? `${nearest.scheme_name} · ${deadlineDate(nearest.deadline_label)}`
            : "Belum ada proyek yang berjalan."}
        </p>
      </article>

      <article className="card-surface p-gutter-lg">
        <div className="flex items-start justify-between gap-gutter-sm">
          <p className="text-label-md text-on-surface-variant">
            Masalah Wajib Diperbaiki
          </p>
          <IconAlert
            className={`size-5 shrink-0 ${hasPenggugur ? "text-error" : "text-on-surface-variant"}`}
          />
        </div>
        <p
          className={`mt-gutter-sm font-serif text-[32px] font-bold leading-10 tabular-nums ${
            hasPenggugur ? "text-error" : "text-success"
          }`}
        >
          {summary.openPenggugur} masalah
        </p>
        <p className="mt-1 text-body-sm text-on-surface-variant">
          {summary.projectsWithPenggugur > 0
            ? `Pada ${summary.projectsWithPenggugur} proposal yang belum dikirim`
            : "Tidak ada masalah wajib yang terbuka."}
        </p>
      </article>

      <article className="card-surface p-gutter-lg">
        <div className="flex items-start justify-between gap-gutter-sm">
          <p className="text-label-md text-on-surface-variant">
            Peringatan Referensi
          </p>
          <IconShield className="size-5 shrink-0 text-on-surface-variant" />
        </div>
        <p className="mt-gutter-sm font-serif text-[32px] font-bold leading-10 tabular-nums">
          0 peringatan
        </p>
        <p className="mt-1 text-body-sm text-on-surface-variant">
          Ringkasan pustaka tampil setelah pemeriksaan referensi.
        </p>
      </article>
    </div>
  );
}

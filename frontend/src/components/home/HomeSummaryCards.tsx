import {
  IconBell,
  IconClock,
  IconPlaylistRemove,
} from "@/components/icons";
import type { ProjectSummary } from "@/lib/home/summary";
import {
  deadlineCountdown,
  deadlineDate,
  schemeLabel,
} from "@/lib/home/summary";

interface HomeSummaryCardsProps {
  summary: ProjectSummary;
}

export function HomeSummaryCards({ summary }: HomeSummaryCardsProps) {
  const nearest = summary.nearestDeadline;
  const hasPenggugur = summary.openPenggugur > 0;
  const hasRetracted = summary.retractedArticles > 0;

  return (
    <div className="grid gap-gutter-md lg:grid-cols-3">
      <article className="card-surface p-6">
        <div className="flex items-start justify-between gap-gutter-sm">
          <p className="text-[10.5px] font-bold leading-[14px] tracking-[0.3px] text-on-surface">Batas Waktu Terdekat</p>
          <IconClock className="size-5 shrink-0 text-on-surface-variant" />
        </div>
        <p className="mt-1 font-mono text-[22px] font-medium leading-[28px] tabular-nums">
          {nearest ? deadlineCountdown(nearest.days_remaining_wib) : "—"}
        </p>
        <p className="mt-1 text-[11.5px] leading-[18px] tracking-[0.1px] text-on-surface-variant">
          {nearest
            ? `${schemeLabel(nearest.scheme_name)} · ${deadlineDate(nearest.deadline_label)}`
            : "Belum ada proyek yang berjalan."}
        </p>
      </article>

      <article className="card-surface p-6">
        <div className="flex items-start justify-between gap-gutter-sm">
          <p className="text-[10.5px] font-bold leading-[14px] tracking-[0.3px] text-on-surface">Masalah Wajib Diperbaiki</p>
          <IconPlaylistRemove
            className={`size-5 shrink-0 ${hasPenggugur ? "text-error" : "text-on-surface-variant"}`}
          />
        </div>
        <p
          className={`mt-1 font-mono text-[22px] font-medium leading-[28px] tabular-nums ${
            hasPenggugur ? "text-error" : "text-success"
          }`}
        >
          {summary.openPenggugur} masalah
        </p>
        <p className="mt-1 text-[11.5px] leading-[18px] tracking-[0.1px] text-on-surface-variant">
          {summary.projectsWithPenggugur > 0
            ? `Pada ${summary.projectsWithPenggugur} proposal yang belum dikirim`
            : "Tidak ada masalah wajib yang terbuka."}
        </p>
      </article>

      <article className="card-surface p-6">
        <div className="flex items-start justify-between gap-gutter-sm">
          <p className="text-[10.5px] font-bold leading-[14px] tracking-[0.3px] text-on-surface">Peringatan Referensi</p>
          <IconBell
            className={`size-5 shrink-0 ${hasRetracted ? "text-warning" : "text-on-surface-variant"}`}
          />
        </div>
        <p className="mt-1 font-mono text-[22px] font-medium leading-[28px] tabular-nums">
          {summary.retractedArticles} peringatan
        </p>
        <p className="mt-1 text-[11.5px] leading-[18px] tracking-[0.1px] text-on-surface-variant">
          {hasRetracted
            ? `${summary.retractedArticles} artikel ditarik penerbit pada proposal lama`
            : "Ringkasan pustaka tampil setelah pemeriksaan referensi."}
        </p>
      </article>
    </div>
  );
}

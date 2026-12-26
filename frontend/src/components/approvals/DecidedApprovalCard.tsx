import Link from "next/link";

import { StatusBadge } from "@/components/tracking/StatusBadge";
import { listSummary, type ApprovalData } from "@/lib/approvals/model";

interface DecidedApprovalCardProps {
  data: ApprovalData;
}

export function DecidedApprovalCard({ data }: DecidedApprovalCardProps) {
  const failed = data.runStatus === "failed";
  const automatic = data.automaticDecision && data.runStatus === "completed";
  const title = failed
    ? "Persetujuan Final Gagal Dilanjutkan"
    : automatic
      ? "Persetujuan Final Diputuskan Otomatis"
      : "Persetujuan Final Tersimpan";
  const badge = failed ? "Gagal Dilanjutkan" : automatic ? "Otomatis" : "Tersimpan";
  const summary = listSummary(data).text;
  return (
    <section
      className={`card-surface p-gutter-md sm:p-gutter-lg ${
        failed ? "border-error" : "border-success"
      }`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-label-lg text-on-surface">{title}</h2>
        <StatusBadge tone={failed ? "error" : "success"}>{badge}</StatusBadge>
      </div>
      <p className="mt-2 text-body-sm text-on-surface-variant">
        {failed
          ? "Keputusan sudah tercatat, tetapi agen gagal melanjutkan pembuatan paket. Periksa Riwayat."
          : automatic
            ? "Persetujuan Final diputuskan otomatis oleh sistem atas nama pemilik proyek. Layar ini hanya ringkasan baca-saja."
            : `${data.researcherName} telah memutuskan temuan dan paket final ${data.nextVersion} diproses.`}
      </p>
      {data.findings.length > 0 ? (
        <p className="mt-2 font-mono text-mono-sm text-on-surface-variant">
          Ringkasan keputusan: {summary}
        </p>
      ) : null}
      <p className="mt-2 font-mono text-mono-sm text-on-surface-variant">
        Tercatat: {data.decidedAtLabel ?? "—"}
      </p>
      <div className="mt-3 flex flex-wrap gap-2 text-label-sm">
        <Link
          className="rounded-full border border-outline-variant px-3 py-1 text-primary hover:bg-surface-container-low"
          href={`/projects/${data.projectId}/ruang-kerja`}
        >
          Buka Ruang Kerja
        </Link>
        <Link
          className="rounded-full border border-outline-variant px-3 py-1 text-primary hover:bg-surface-container-low"
          href={`/projects/${data.projectId}/riwayat`}
        >
          Lihat Riwayat
        </Link>
      </div>
    </section>
  );
}

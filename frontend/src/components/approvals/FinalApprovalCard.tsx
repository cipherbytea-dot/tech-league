import { IconCheckCircle } from "@/components/icons";
import { StatusBadge } from "@/components/tracking/StatusBadge";
import {
  canSubmitFinalApproval,
  type ApprovalData,
} from "@/lib/approvals/model";

interface FinalApprovalCardProps {
  data: ApprovalData;
  confirmed: boolean;
  busy: boolean;
  onConfirmedChange: (confirmed: boolean) => void;
  onSubmit: () => void;
}

export function FinalApprovalCard({
  data,
  confirmed,
  busy,
  onConfirmedChange,
  onSubmit,
}: FinalApprovalCardProps) {
  if (!data.pendingApproval) {
    const failed = data.runStatus === "failed";
    return (
      <section
        className={`card-surface p-gutter-md sm:p-gutter-lg ${
          failed ? "border-error" : "border-success"
        }`}
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-label-lg text-on-surface">
            Persetujuan Final Tersimpan
          </h2>
          <StatusBadge tone={failed ? "error" : "success"}>
            {failed ? "Gagal Dilanjutkan" : "Tersimpan"}
          </StatusBadge>
        </div>
        <p className="mt-2 text-body-sm text-on-surface-variant">
          {failed
            ? "Keputusan sudah tercatat, tetapi agen gagal melanjutkan pembuatan paket. Periksa Riwayat."
            : `${data.researcherName} telah memutuskan temuan dan paket final ${data.nextVersion} diproses.`}
        </p>
        <p className="mt-2 font-mono text-mono-sm text-on-surface-variant">
          Tercatat: {data.decidedAtLabel ?? "—"}
        </p>
      </section>
    );
  }

  const canSubmit = canSubmitFinalApproval(data, confirmed) && !busy;
  const empty = data.findings.length === 0;

  return (
    <section className="card-surface p-gutter-md sm:p-gutter-lg">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-label-lg text-on-surface">Persetujuan Final</h2>
        <span className="font-mono text-mono-sm text-on-surface-variant">
          {data.researcherName}
        </span>
      </div>

      <label className="mt-3 flex items-start gap-2 rounded-md border border-outline-variant bg-surface-container-low px-3 py-2.5 text-body-sm text-on-surface">
        <input
          checked={confirmed}
          className="mt-0.5 size-4 shrink-0 accent-primary"
          disabled={busy}
          onChange={(event) => onConfirmedChange(event.target.checked)}
          type="checkbox"
        />
        <span>
          {empty
            ? `Saya memahami tidak ada temuan terbuka dan menyetujui agen melanjutkan pembuatan berkas ${data.nextVersion}.`
            : `Saya telah memeriksa perbandingan lama dan baru di samping serta menyetujui keputusan ini diterapkan ke berkas ${data.nextVersion}.`}
        </span>
      </label>

      <button
        className="mt-3 inline-flex w-full items-center justify-center gap-2 rounded-full bg-primary px-5 py-2.5 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container disabled:cursor-not-allowed disabled:opacity-60"
        disabled={!canSubmit}
        onClick={onSubmit}
        type="button"
      >
        <IconCheckCircle className="size-4" />
        {busy ? "Menyimpan..." : "Simpan Persetujuan Final"}
      </button>

      <p className="mt-2 text-body-sm text-on-surface-variant">
        {empty
          ? "Persetujuan tanpa keputusan dicatat di audit lalu agen melanjutkan."
          : "Setelah disimpan, agen membuat revisi dan paket final tanpa menunggu langkah lain."}
      </p>
    </section>
  );
}

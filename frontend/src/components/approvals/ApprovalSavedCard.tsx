import { IconRefresh } from "@/components/icons";
import { StatusBadge } from "@/components/tracking/StatusBadge";
import {
  canRetrySendPackage,
  type ApprovalData,
} from "@/lib/approvals/model";

interface ApprovalSavedCardProps {
  data: ApprovalData;
  retryingSend: boolean;
  onRetrySend: () => void;
}

export function ApprovalSavedCard({
  data,
  retryingSend,
  onRetrySend,
}: ApprovalSavedCardProps) {
  const failed = data.runStatus === "failed";
  const canRetry = canRetrySendPackage(data);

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
          ? "Keputusan sudah tercatat, tetapi paket final belum terkirim. Periksa Riwayat atau kirim ulang paket."
          : `${data.researcherName} telah memutuskan temuan dan paket final ${data.nextVersion} diproses.`}
      </p>
      <p className="mt-2 font-mono text-mono-sm text-on-surface-variant">
        Tercatat: {data.decidedAtLabel ?? "—"}
      </p>
      {failed && canRetry ? (
        <>
          <button
            className="mt-3 inline-flex w-full items-center justify-center gap-2 rounded-full bg-primary px-5 py-2.5 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container disabled:cursor-not-allowed disabled:opacity-60"
            disabled={retryingSend}
            onClick={onRetrySend}
            type="button"
          >
            <IconRefresh className="size-4" />
            {retryingSend ? "Mengirim ulang..." : "Kirim Ulang Paket"}
          </button>
          <p className="mt-2 text-body-sm text-on-surface-variant">
            Pengiriman ulang hanya mengulang pengiriman paket yang gagal;
            keputusan Persetujuan Final tidak diubah.
          </p>
        </>
      ) : null}
    </section>
  );
}

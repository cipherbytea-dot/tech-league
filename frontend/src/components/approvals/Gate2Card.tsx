import { IconLock, IconShield } from "@/components/icons";
import {
  canAuthorizeGate2,
  canOpenGate2Decision,
  reviewerHint,
  type ApprovalGateData,
} from "@/lib/approvals/model";

import { Gate2TerminalCard } from "./Gate2TerminalCard";

interface Gate2CardProps {
  data: ApprovalGateData;
  confirmed: boolean;
  busy: boolean;
  onConfirmedChange: (confirmed: boolean) => void;
  onAuthorize: () => void;
  onReject: () => void;
}

export function Gate2Card({
  data,
  confirmed,
  busy,
  onConfirmedChange,
  onAuthorize,
  onReject,
}: Gate2CardProps) {
  if (data.gate2Authorized || data.gate2Rejected) {
    return <Gate2TerminalCard data={data} />;
  }

  const canAct = canOpenGate2Decision(data);
  const hint = reviewerHint(data);
  const canAuthorize = canAuthorizeGate2(data, confirmed) && !busy;

  return (
    <section className="card-surface p-gutter-md sm:p-gutter-lg">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-label-lg text-on-surface">2. Otorisasi Peninjau</h2>
        <span className="font-mono text-mono-sm text-on-surface-variant">
          {data.peninjauName}
        </span>
      </div>

      <p className="mt-2 text-body-sm text-on-surface-variant">
        Hanya Peninjau yang dapat mengesahkan pembuatan berkas final dan
        mencatat versi {data.nextVersion} ke Riwayat.
      </p>

      {canAct ? (
        <label className="mt-3 flex items-start gap-2 rounded-md border border-outline-variant bg-surface-container-low px-3 py-2.5 text-body-sm text-on-surface">
          <input
            checked={confirmed}
            className="mt-0.5 size-4 shrink-0 accent-primary"
            disabled={busy}
            onChange={(event) => onConfirmedChange(event.target.checked)}
            type="checkbox"
          />
          <span>
            Saya telah meninjau hasil pemeriksaan dan menyetujui pembuatan
            berkas akhir {data.nextVersion} untuk dikirim.
          </span>
        </label>
      ) : null}

      <button
        className="mt-3 inline-flex w-full items-center justify-center gap-2 rounded-full bg-primary px-5 py-2.5 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container disabled:cursor-not-allowed disabled:opacity-60"
        disabled={!canAct || !canAuthorize}
        onClick={onAuthorize}
        type="button"
      >
        {canAct ? (
          <IconShield className="size-4" />
        ) : (
          <IconLock className="size-4" />
        )}
        {busy ? "Memproses..." : "Otorisasi & Buat Berkas Akhir"}
      </button>

      {canAct ? (
        <button
          className="mt-2 w-full rounded-full border border-error px-5 py-2 text-label-md text-error transition-colors duration-100 ease-out hover:bg-error-container disabled:cursor-not-allowed disabled:opacity-60"
          disabled={busy}
          onClick={onReject}
          type="button"
        >
          Tolak Pengiriman
        </button>
      ) : null}

      {hint ? (
        <p
          className={`mt-2 text-body-sm ${
            canAct ? "text-success" : "text-on-surface-variant"
          }`}
        >
          {hint}
        </p>
      ) : null}
    </section>
  );
}

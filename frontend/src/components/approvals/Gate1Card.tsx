import { IconCheckCircle } from "@/components/icons";
import { StatusBadge } from "@/components/tracking/StatusBadge";
import {
  canSubmitGate1,
  type ApprovalGateData,
} from "@/lib/approvals/model";

interface Gate1CardProps {
  data: ApprovalGateData;
  confirmed: boolean;
  busy: boolean;
  onConfirmedChange: (confirmed: boolean) => void;
  onSubmit: () => void;
}

export function Gate1Card({
  data,
  confirmed,
  busy,
  onConfirmedChange,
  onSubmit,
}: Gate1CardProps) {
  if (data.gate1Submitted) {
    return (
      <section className="card-surface border-success p-gutter-md sm:p-gutter-lg">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-label-lg text-on-surface">
            1. Konfirmasi Pengusul
          </h2>
          <StatusBadge tone="success">Disetujui</StatusBadge>
        </div>
        <p className="mt-2 text-body-sm text-on-surface-variant">
          {data.pengusulName} telah menyetujui seluruh perubahan dan
          perbandingan berkas {data.draftVersion} ke {data.nextVersion}.
        </p>
        <p className="mt-2 font-mono text-mono-sm text-on-surface-variant">
          Tercatat: {data.gate1SubmittedLabel ?? "—"}
        </p>
      </section>
    );
  }

  if (data.role !== "pengusul") {
    return (
      <section className="card-surface p-gutter-md sm:p-gutter-lg">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-label-lg text-on-surface">
            1. Konfirmasi Pengusul
          </h2>
          <StatusBadge tone="neutral">Menunggu Pengusul</StatusBadge>
        </div>
        <p className="mt-2 text-body-sm text-on-surface-variant">
          Pengusul belum menyimpan persetujuan tahap 1 untuk berkas{" "}
          {data.nextVersion}.
        </p>
      </section>
    );
  }

  const canSubmit = canSubmitGate1(data, confirmed) && !busy;

  return (
    <section className="card-surface p-gutter-md sm:p-gutter-lg">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-label-lg text-on-surface">1. Konfirmasi Pengusul</h2>
        <span className="font-mono text-mono-sm text-on-surface-variant">
          {data.pengusulName}
        </span>
      </div>

      <label className="mt-3 flex items-start gap-2 rounded-md border border-outline-variant bg-surface-container-low px-3 py-2.5 text-body-sm text-on-surface">
        <input
          checked={confirmed}
          className="mt-0.5 size-4 shrink-0 accent-primary"
          disabled={busy || data.gate1Submitted}
          onChange={(event) => onConfirmedChange(event.target.checked)}
          type="checkbox"
        />
        <span>
          Saya telah memeriksa perbandingan lama dan baru di samping serta
          menyetujui penerapannya ke berkas {data.nextVersion}.
        </span>
      </label>

      <button
        className="mt-3 inline-flex w-full items-center justify-center gap-2 rounded-full bg-primary px-5 py-2.5 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container disabled:cursor-not-allowed disabled:opacity-60"
        disabled={!canSubmit}
        onClick={onSubmit}
        type="button"
      >
        <IconCheckCircle className="size-4" />
        {busy ? "Menyimpan..." : "Simpan Persetujuan Pengusul"}
      </button>

      <p className="mt-2 text-body-sm text-on-surface-variant">
        Anda dapat mengubah keputusan per temuan sebelum persetujuan disimpan.
      </p>
    </section>
  );
}

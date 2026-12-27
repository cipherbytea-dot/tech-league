"use client";

import { listSummary, type ApprovalData } from "@/lib/approvals/model";

import { ApprovalModal } from "./ApprovalModal";

interface ConfirmFinalApprovalDialogProps {
  busy: boolean;
  data: ApprovalData;
  error: string | null;
  onClose: () => void;
  onConfirm: () => void;
  open: boolean;
}

export function ConfirmFinalApprovalDialog({
  busy,
  data,
  error,
  onClose,
  onConfirm,
  open,
}: ConfirmFinalApprovalDialogProps) {
  if (!open) {
    return null;
  }
  return (
    <ApprovalModal
      footer={
        <>
          <button
            autoFocus
            className="rounded-full border border-outline-variant bg-surface-container-lowest px-5 py-2 text-label-md text-on-surface transition-colors duration-100 ease-out hover:bg-surface-container-low disabled:opacity-60"
            disabled={busy}
            onClick={onClose}
            type="button"
          >
            Batal
          </button>
          <button
            className="rounded-full bg-primary px-5 py-2 text-label-md text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container disabled:opacity-60"
            disabled={busy}
            onClick={onConfirm}
            type="button"
          >
            {busy ? "Menyimpan..." : "Ya, Setuju"}
          </button>
        </>
      }
      onClose={onClose}
      subtitle={`Berkas ${data.draftVersion} → ${data.nextVersion}`}
      title="Setujui Persetujuan Final?"
      titleId="confirm-final-approval-title"
    >
      <div className="space-y-2 text-body-sm text-on-surface">
        <p>
          Apakah Anda yakin menyetujui Persetujuan Final ini? Keputusan
          disimpan lebih dulu, lalu agen membuat berkas revisi dan paket final.
        </p>
        <p className="font-mono text-mono-sm tabular-nums text-on-surface-variant">
          {data.findings.length} temuan · {listSummary(data).text}
        </p>
        <p className="text-on-surface-variant">
          Berkas asli tidak diubah dan keputusan ini tidak dapat dibatalkan
          dari layar ini.
        </p>
        {error ? (
          <p
            className="rounded-md border border-error bg-error-container px-3 py-2 text-body-sm text-on-error-container"
            role="alert"
          >
            {error}
          </p>
        ) : null}
      </div>
    </ApprovalModal>
  );
}

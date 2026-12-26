"use client";

import { ApprovalModal } from "./ApprovalModal";

interface ApproveAllDialogProps {
  busy: boolean;
  count: number;
  onClose: () => void;
  onConfirm: () => void;
  open: boolean;
}

export function ApproveAllDialog({
  busy,
  count,
  onClose,
  onConfirm,
  open,
}: ApproveAllDialogProps) {
  if (!open) {
    return null;
  }
  return (
    <ApprovalModal
      footer={
        <>
          <button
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
            {busy ? "Menyimpan..." : "Setujui Semua"}
          </button>
        </>
      }
      onClose={onClose}
      subtitle={`${count} temuan akan diterima apa adanya.`}
      title="Setujui Semua Temuan?"
      titleId="approve-all-title"
    >
      <p className="text-body-sm text-on-surface-variant">
        Keputusan dikirim ke endpoint Persetujuan Final lama dengan kunci
        idempotensi. Setelah tersimpan, agen melanjutkan revisi dan paket final.
        Berkas asli tidak diubah.
      </p>
    </ApprovalModal>
  );
}

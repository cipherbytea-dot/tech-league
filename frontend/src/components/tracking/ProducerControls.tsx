"use client";

import { useState } from "react";

import { IconBan } from "@/components/icons";

import { CancelRunDialog } from "./CancelRunDialog";

interface ProducerControlsProps {
  awaitingApproval: boolean;
  cancelError: string | null;
  onCancel: () => Promise<void>;
}

export function ProducerControls({
  awaitingApproval,
  cancelError,
  onCancel,
}: ProducerControlsProps) {
  const [open, setOpen] = useState(false);

  async function handleConfirm() {
    setOpen(false);
    await onCancel();
  }

  return (
    <section
      aria-labelledby="producer-controls-title"
      className="rounded-md border border-secondary-container bg-secondary-container p-gutter-md sm:p-gutter-lg"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-title-md" id="producer-controls-title">
          Kendali Peneliti
        </h2>
        <button
          className="inline-flex items-center gap-1.5 text-label-lg text-error underline decoration-error/40 underline-offset-4 transition-colors duration-100 ease-out hover:decoration-error"
          onClick={() => setOpen(true)}
          type="button"
        >
          <IconBan className="size-4" />
          Batalkan &amp; Ubah Berkas
        </button>
      </div>
      <p className="mt-2 text-body-md text-on-surface-variant">
        {awaitingApproval
          ? "Selama pemeriksaan berjalan, berkas asli Anda tidak diubah. Pemeriksaan ini menunggu Persetujuan Final Anda di halaman Persetujuan."
          : "Selama pemeriksaan berjalan, berkas asli Anda tidak diubah. Keputusan Persetujuan Final dicatat otomatis oleh sistem dan dapat ditinjau di halaman Persetujuan serta Riwayat."}
      </p>
      {cancelError ? (
        <p className="mt-2 text-body-sm text-error" role="alert">
          Pemeriksaan tidak dapat dibatalkan: {cancelError}
        </p>
      ) : null}

      <CancelRunDialog
        onClose={() => setOpen(false)}
        onConfirm={handleConfirm}
        open={open}
      />
    </section>
  );
}

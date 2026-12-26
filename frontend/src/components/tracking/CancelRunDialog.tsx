"use client";

import { useEffect, useRef } from "react";

import { IconAlert, IconClose } from "@/components/icons";

interface CancelRunDialogProps {
  open: boolean;
  onClose: () => void;
  onConfirm: () => void;
}

export function CancelRunDialog({
  open,
  onClose,
  onConfirm,
}: CancelRunDialogProps) {
  const cancelRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) {
      return;
    }

    cancelRef.current?.focus();
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onClose();
      }
    }

    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      document.body.style.overflow = previousOverflow;
    };
  }, [onClose, open]);

  if (!open) {
    return null;
  }

  return (
    <div
      className="animate-backdrop-fade fixed inset-0 z-50 flex items-center justify-center bg-on-surface/40 p-gutter-md"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) {
          onClose();
        }
      }}
      role="presentation"
    >
      <div
        aria-describedby="cancel-run-description"
        aria-labelledby="cancel-run-title"
        aria-modal="true"
        className="animate-dialog-in w-full max-w-md rounded-md border border-outline-variant bg-surface-container-lowest p-gutter-lg"
        role="alertdialog"
      >
        <div className="flex items-start gap-3">
          <span className="flex size-10 shrink-0 items-center justify-center rounded-md bg-error-container text-on-error-container">
            <IconAlert className="size-5" />
          </span>
          <div className="min-w-0 flex-1">
            <h2 className="font-serif text-headline-md" id="cancel-run-title">
              Batalkan pemeriksaan?
            </h2>
            <p
              className="mt-2 text-body-md text-on-surface-variant"
              id="cancel-run-description"
            >
              Pemeriksaan yang berjalan akan dihentikan. Berkas asli tidak
              diubah dan hasil yang sudah selesai tetap tersimpan. Tidak ada
              berkas yang dikirim atau ditulis permanen.
            </p>
          </div>
          <button
            aria-label="Tutup dialog pembatalan"
            className="rounded-md p-1.5 text-on-surface-variant hover:bg-surface-container-low"
            onClick={onClose}
            type="button"
          >
            <IconClose className="size-5" />
          </button>
        </div>
        <div className="mt-gutter-lg flex flex-col-reverse gap-gutter-sm sm:flex-row sm:justify-end">
          <button
            className="rounded-full border border-outline px-5 py-2 text-label-lg transition-colors duration-100 ease-out hover:bg-surface-container-low"
            onClick={onClose}
            ref={cancelRef}
            type="button"
          >
            Lanjutkan Pemeriksaan
          </button>
          <button
            className="rounded-full bg-error px-5 py-2 text-label-lg text-on-error transition-colors duration-100 ease-out hover:bg-on-error-container"
            onClick={onConfirm}
            type="button"
          >
            Batalkan Pemeriksaan
          </button>
        </div>
      </div>
    </div>
  );
}

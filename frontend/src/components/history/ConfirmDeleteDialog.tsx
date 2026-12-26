"use client";

import { useRef } from "react";

import { IconAlert, IconClose } from "@/components/icons";
import { useDialogFocus } from "@/lib/history/useDialogFocus";

interface ConfirmDeleteDialogProps {
  open: boolean;
  pending: boolean;
  onClose: () => void;
  onConfirm: () => void;
}

export function ConfirmDeleteDialog({
  open,
  pending,
  onClose,
  onConfirm,
}: ConfirmDeleteDialogProps) {
  if (!open) {
    return null;
  }
  return (
    <ConfirmDeleteDialogContent
      onClose={onClose}
      onConfirm={onConfirm}
      pending={pending}
    />
  );
}

function ConfirmDeleteDialogContent({
  pending,
  onClose,
  onConfirm,
}: Omit<ConfirmDeleteDialogProps, "open">) {
  const dialogRef = useRef<HTMLDivElement>(null);
  const cancelRef = useRef<HTMLButtonElement>(null);

  function requestClose() {
    if (!pending) {
      onClose();
    }
  }

  useDialogFocus(dialogRef, cancelRef, requestClose);

  return (
    <div
      className="animate-backdrop-fade fixed inset-0 z-50 flex items-center justify-center bg-on-surface/40 p-gutter-md"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) {
          requestClose();
        }
      }}
      role="presentation"
    >
      <div
        aria-describedby="confirm-delete-description"
        aria-labelledby="confirm-delete-title"
        aria-modal="true"
        className="animate-dialog-in w-full max-w-md rounded-md border border-outline-variant bg-surface-container-lowest p-gutter-lg"
        ref={dialogRef}
        role="alertdialog"
      >
        <div className="flex items-start gap-3">
          <span className="flex size-10 shrink-0 items-center justify-center rounded-md bg-error-container text-on-error-container">
            <IconAlert className="size-5" />
          </span>
          <div className="min-w-0 flex-1">
            <h2 className="font-serif text-headline-md" id="confirm-delete-title">
              Hapus proyek?
            </h2>
            <p
              className="mt-2 text-body-md text-on-surface-variant"
              id="confirm-delete-description"
            >
              Apakah Anda yakin ingin menghapus proyek ini? Dokumen, revisi, dan
              seluruh jejaknya akan dihapus permanen. Tindakan ini tidak dapat
              dibatalkan.
            </p>
          </div>
          <button
            aria-label="Tutup dialog hapus proyek"
            className="rounded-md p-1.5 text-on-surface-variant hover:bg-surface-container-low disabled:cursor-not-allowed disabled:opacity-50"
            disabled={pending}
            onClick={requestClose}
            type="button"
          >
            <IconClose className="size-5" />
          </button>
        </div>
        <div className="mt-gutter-lg flex flex-col-reverse gap-gutter-sm sm:flex-row sm:justify-end">
          <button
            className="rounded-full border border-outline px-5 py-2 text-label-lg transition-colors duration-100 ease-out hover:bg-surface-container-low disabled:cursor-not-allowed disabled:opacity-50"
            disabled={pending}
            onClick={requestClose}
            ref={cancelRef}
            type="button"
          >
            Batal
          </button>
          <button
            className="rounded-full bg-error px-5 py-2 text-label-lg text-on-error transition-colors duration-100 ease-out hover:bg-on-error-container disabled:cursor-not-allowed disabled:opacity-50"
            disabled={pending}
            onClick={onConfirm}
            type="button"
          >
            {pending ? "Menghapus…" : "Ya, Hapus"}
          </button>
        </div>
      </div>
    </div>
  );
}

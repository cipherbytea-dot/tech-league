"use client";

import { useRef } from "react";

import { AuthAlert } from "@/components/auth/AuthAlert";
import { useDialogFocus } from "@/lib/history/useDialogFocus";

interface RemoveAccountDialogProps {
  email: string | null;
  pending: boolean;
  error: string | null;
  onClose: () => void;
  onConfirm: () => void;
}

export function RemoveAccountDialog({
  email,
  pending,
  error,
  onClose,
  onConfirm,
}: RemoveAccountDialogProps) {
  if (!email) {
    return null;
  }
  return (
    <RemoveAccountDialogContent
      email={email}
      error={error}
      onClose={onClose}
      onConfirm={onConfirm}
      pending={pending}
    />
  );
}

function RemoveAccountDialogContent({
  email,
  pending,
  error,
  onClose,
  onConfirm,
}: Omit<RemoveAccountDialogProps, "email"> & { email: string }) {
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
        aria-describedby={
          error
            ? "remove-account-description remove-account-error"
            : "remove-account-description"
        }
        aria-labelledby="remove-account-title"
        aria-modal="true"
        aria-busy={pending}
        className="animate-dialog-in w-full max-w-md rounded-md border border-outline-variant bg-surface-container-lowest p-gutter-lg"
        ref={dialogRef}
        role="alertdialog"
      >
        <h2
          className="font-serif text-headline-md text-on-surface"
          id="remove-account-title"
        >
          Hapus akun?
        </h2>
        <p
          className="mt-2 text-body-md text-on-surface-variant"
          id="remove-account-description"
        >
          Akun <strong className="text-on-surface">{email}</strong> akan
          dihapus. Bila akun ini sedang aktif, akun di server dihapus lebih
          dulu sebelum sesi dan daftar lokal dibersihkan.
        </p>
        {error ? (
          <div className="mt-4" id="remove-account-error">
            <AuthAlert tone="error">{error}</AuthAlert>
          </div>
        ) : null}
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
            {pending ? "Menghapus…" : "Ya, hapus"}
          </button>
        </div>
      </div>
    </div>
  );
}

"use client";

import { useEffect, useRef } from "react";
import { createPortal } from "react-dom";

import { IconClose, IconLogout } from "@/components/icons";
import { useDialogFocus } from "@/lib/history/useDialogFocus";

interface LogoutConfirmDialogProps {
  open: boolean;
  name: string;
  onClose: () => void;
  onConfirm: () => void;
}

export function LogoutConfirmDialog({
  open,
  name,
  onClose,
  onConfirm,
}: LogoutConfirmDialogProps) {
  const dialogRef = useRef<HTMLDivElement>(null);
  const closeRef = useRef<HTMLButtonElement>(null);
  const cancelRef = useRef<HTMLButtonElement>(null);

  useDialogFocus(dialogRef, cancelRef, onClose, open);

  useEffect(() => {
    if (!open) {
      return;
    }
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = previousOverflow;
    };
  }, [open]);

  if (!open) {
    return null;
  }

  // Portal ke body agar dialog tidak terkurung containing block sidebar
  // seluler yang memakai transform untuk animasi geser.
  if (typeof document === "undefined") {
    return null;
  }

  return createPortal(
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-on-surface/40 p-gutter-md"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) {
          onClose();
        }
      }}
      role="presentation"
    >
      <div
        aria-labelledby="logout-title"
        aria-modal="true"
        className="w-full max-w-[450px] overflow-hidden rounded-md border border-outline-variant bg-surface-container-lowest"
        ref={dialogRef}
        role="alertdialog"
      >
        <div className="flex items-center justify-between gap-4 px-6 pb-4 pt-5">
          <div className="flex items-center gap-2.5">
            <IconLogout className="size-5 text-error" />
            <h2
              className="font-serif text-[22px] font-bold leading-[28px] text-on-surface"
              id="logout-title"
            >
              Keluar dari Telisik?
            </h2>
          </div>
          <button
            aria-label="Tutup konfirmasi keluar"
            className="flex size-8 shrink-0 items-center justify-center rounded-md border border-outline-variant text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low"
            onClick={onClose}
            ref={closeRef}
            type="button"
          >
            <IconClose className="size-4" />
          </button>
        </div>
        <div className="border-t border-outline-variant px-6 py-4">
          <p className="text-body-md text-on-surface">
            Apakah Anda yakin akan keluar dari akun{" "}
            <strong className="font-bold">{name}</strong>?
          </p>
          <p className="mt-1.5 text-[11px] leading-[17px] text-on-surface-variant">
            Seluruh draf dan hasil pemeriksaan yang sudah tersimpan tetap aman
            selama 7 hari.
          </p>
        </div>
        <div className="flex justify-end gap-2 border-t border-outline-variant bg-surface-container-low px-6 py-4">
          <button
            className="rounded-md border border-outline bg-surface-container-lowest px-4 py-1.5 text-label-md text-on-surface transition-colors duration-100 ease-out hover:bg-surface-container"
            onClick={onClose}
            ref={cancelRef}
            type="button"
          >
            Tidak
          </button>
          <button
            className="inline-flex items-center gap-1.5 rounded-md bg-error px-4 py-1.5 text-label-md text-on-error transition-colors duration-100 ease-out hover:bg-on-error-container"
            onClick={onConfirm}
            type="button"
          >
            <IconLogout className="size-3.5" />
            Ya, Keluar
          </button>
        </div>
      </div>
    </div>,
    document.body,
  );
}

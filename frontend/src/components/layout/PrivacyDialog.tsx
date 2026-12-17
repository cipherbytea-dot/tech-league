"use client";

import { useEffect, useRef, useState } from "react";

import { IconClose, IconShield } from "@/components/icons";

interface PrivacyDialogProps {
  className?: string;
  label?: string;
}

const DEFAULT_TRIGGER_CLASS =
  "text-left text-[11px] font-bold leading-[18px] tracking-[0.3px] text-primary hover:text-primary-container";

export function PrivacyDialog({ className, label }: PrivacyDialogProps) {
  const [open, setOpen] = useState(false);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const closeRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) {
      return;
    }

    closeRef.current?.focus();
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
        triggerRef.current?.focus();
      }
    }

    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      document.body.style.overflow = previousOverflow;
    };
  }, [open]);

  function close() {
    setOpen(false);
    triggerRef.current?.focus();
  }

  return (
    <>
      <button
        className={className ?? DEFAULT_TRIGGER_CLASS}
        onClick={() => setOpen(true)}
        ref={triggerRef}
        type="button"
      >
        {label ?? "Kebijakan Privasi (simpan 7 hari)"}
      </button>
      {open ? (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-on-surface/40 p-gutter-md"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) {
              close();
            }
          }}
          role="presentation"
        >
          <div
            aria-labelledby="privacy-title"
            aria-modal="true"
            className="w-full max-w-lg rounded-md border border-outline-variant bg-surface-container-lowest p-gutter-lg"
            role="dialog"
          >
            <div className="flex items-start justify-between gap-gutter-md">
              <div className="flex items-center gap-3">
                <span className="flex size-10 items-center justify-center rounded-md bg-secondary-container text-on-secondary-container">
                  <IconShield className="size-5" />
                </span>
                <h2 className="font-serif text-headline-md" id="privacy-title">
                  Kebijakan Privasi
                </h2>
              </div>
              <button
                aria-label="Tutup kebijakan privasi"
                className="rounded-md p-1.5 text-on-surface-variant hover:bg-surface-container-low"
                onClick={close}
                type="button"
              >
                <IconClose className="size-5" />
              </button>
            </div>
            <div className="mt-gutter-lg space-y-3 text-body-md text-on-surface-variant">
              <p>
                Telisik menyimpan data proyek selama <strong>7 hari</strong>{" "}
                sejak aktivitas terakhir. Setelah itu data dihapus otomatis.
              </p>
              <p>
                Berkas terisolasi per pemilik. Log sistem tidak memuat isi
                proposal, kutipan, atau data pribadi.
              </p>
              <p>
                Hasil pemeriksaan adalah alat bantu awal, bukan keputusan resmi
                lembaga pemberi proposal.
              </p>
              <p>Data demo sepenuhnya sintetis.</p>
            </div>
            <div className="mt-gutter-lg flex justify-end">
              <button
                className="rounded-full bg-primary px-6 py-2 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container"
                onClick={close}
                ref={closeRef}
                type="button"
              >
                Mengerti
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
}

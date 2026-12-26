"use client";

import { useEffect, useRef, useState } from "react";

import {
  IconClose,
  IconDocument,
  IconQuote,
  IconShield,
} from "@/components/icons";

interface PrivacyDialogProps {
  className?: string;
  label?: string;
}

const DEFAULT_TRIGGER_CLASS =
  "text-left text-[11px] font-bold leading-[18px] tracking-[0.3px] text-primary hover:text-primary-container";

const SECTIONS = [
  {
    icon: IconShield,
    title: "Tidak Dipakai Melatih Model AI",
    body: "Berkas Word (.docx) dan PDF Anda hanya dibaca sementara untuk mengukur format, konsistensi anggaran, dan mencocokkan daftar pustaka.",
  },
  {
    icon: IconDocument,
    title: "Penghapusan Otomatis Setelah 7 Hari",
    body: "Seluruh versi draf dan lampiran dihapus otomatis 7 hari setelah proyek dibuat, atau dapat Anda hapus lebih awal melalui halaman Riwayat.",
  },
  {
    icon: IconQuote,
    title: "Alat Bantu Awal, Bukan Keputusan Resmi",
    body: "Status Perlu Ditinjau atau Bermasalah bersifat indikatif untuk membantu koreksi dini, bukan keputusan resmi pemberi dana atau tuduhan pelanggaran akademik.",
  },
] as const;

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
        className={`inline-flex min-h-6 items-center ${className ?? DEFAULT_TRIGGER_CLASS}`}
        onClick={() => setOpen(true)}
        ref={triggerRef}
        type="button"
      >
        {label ?? "Kebijakan Privasi (simpan 7 hari)"}
      </button>
      {open ? (
        <div
          className="animate-backdrop-fade fixed inset-0 z-50 flex items-center justify-center bg-on-surface/40 p-gutter-md"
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
            className="animate-dialog-in w-full max-w-[576px] overflow-hidden rounded-md border border-outline-variant bg-surface-container-lowest"
            role="dialog"
          >
            <div className="flex items-start justify-between gap-4 px-6 pb-4 pt-5">
              <div>
                <h2
                  className="font-serif text-[22px] font-bold leading-[28px] tracking-[-0.2px] text-on-surface"
                  id="privacy-title"
                >
                  Kebijakan Privasi &amp; Masa Simpan 7 Hari
                </h2>
                <p className="mt-1 text-[11px] leading-[17px] text-on-surface-variant">
                  Perlindungan naskah proposal akademik dan batas wewenang
                  pemeriksaan Telisik.
                </p>
              </div>
              <button
                aria-label="Tutup kebijakan privasi"
                className="flex size-8 shrink-0 items-center justify-center rounded-md border border-outline-variant text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low"
                onClick={close}
                type="button"
              >
                <IconClose className="size-4" />
              </button>
            </div>
            <div className="divide-y divide-outline-variant border-t border-outline-variant px-6">
              {SECTIONS.map((section) => (
                <div className="flex gap-3 py-4" key={section.title}>
                  <section.icon className="mt-0.5 size-4 shrink-0 text-primary" />
                  <div>
                    <h3 className="text-[11.5px] font-bold leading-4 tracking-[0.2px] text-on-surface">
                      {section.title}
                    </h3>
                    <p className="mt-0.5 text-[11px] leading-[17px] text-on-surface-variant">
                      {section.body}
                    </p>
                  </div>
                </div>
              ))}
            </div>
            <div className="flex justify-end gap-2 border-t border-outline-variant bg-surface-container-low px-6 py-4">
              <button
                className="rounded-md border border-outline bg-surface-container-lowest px-4 py-1.5 text-label-md text-on-surface transition-colors duration-100 ease-out hover:bg-surface-container"
                onClick={close}
                type="button"
              >
                Tutup
              </button>
              <button
                className="rounded-md bg-primary px-4 py-1.5 text-label-md text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container"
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

import Link from "next/link";

import { IconFolderOpen } from "@/components/icons";

const STEPS = [
  {
    number: "01",
    label: "Unggah",
    title: "Siapkan Draf Word (.docx)",
    body: "Margin, huruf, dan batas halaman diukur pasti dari berkas Word.",
  },
  {
    number: "02",
    label: "Periksa",
    title: "Verifikasi 3 Sumber Pustaka",
    body: "Rujukan dicek bertahap ke Crossref, OpenAlex, dan DOAJ.",
  },
  {
    number: "03",
    label: "Sahkan",
    title: "Persetujuan Final Otomatis",
    body: "Agen memutuskan temuan atas nama pemilik proyek dengan jejak audit auto. Berkas final dan Lampiran Audit dibuat setelah keputusan lengkap.",
  },
];

export function HomeEmptyState() {
  return (
    <section className="card-surface animate-slide-in-8 px-gutter-lg py-8 text-center">
      <div className="mx-auto max-w-[768px]">
        <span className="animate-float-soft mx-auto flex size-12 items-center justify-center rounded-md border border-outline-variant bg-surface-container-low">
          <IconFolderOpen className="size-6 text-primary" />
        </span>
        <h2 className="mt-6 font-serif text-[22px] font-bold leading-[28px] tracking-[-0.3px]">
          Belum Ada Proyek Proposal
        </h2>
        <p className="mx-auto mt-1 max-w-[560px] text-body-md text-on-surface-variant">
          Unggah panduan proposal dan draf Word (.docx) pertama Anda untuk mulai
          memeriksa kepatuhan format, konsistensi anggaran, serta keaslian
          daftar pustaka.
        </p>
        <Link
          className="mt-6 inline-flex items-center gap-2 rounded bg-primary px-[22px] py-[9px] text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container"
          href="/projects/new"
        >
          <span aria-hidden="true" className="text-[16px] leading-none">
            +
          </span>
          Buat Proyek Pertama
        </Link>

        <div className="mt-6 grid gap-[17.5px] border-t border-outline-variant pt-6 text-left md:grid-cols-3">
          {STEPS.map((step) => (
            <div
              className="rounded-md border border-outline-variant bg-surface-container-low px-[15px] py-4"
              key={step.number}
            >
              <p className="relative top-px font-mono text-[11px] font-medium uppercase leading-[14px] tracking-[-0.3px] text-on-surface-variant">
                {step.number} · {step.label}
              </p>
              <p className="mt-1 text-[11px] font-bold leading-5 tracking-[0.2px]">{step.title}</p>
              <p className="mt-0.5 text-[11.75px] leading-[18px] text-on-surface-variant">
                {step.body}
              </p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

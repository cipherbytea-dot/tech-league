import Link from "next/link";

import { IconDocument } from "@/components/icons";

const STEPS = [
  {
    number: "01",
    title: "Unggah",
    body: "Siapkan draf Word (.docx). Margin, huruf, dan batas halaman diukur pasti dari berkas Word.",
  },
  {
    number: "02",
    title: "Periksa",
    body: "Verifikasi 3 sumber pustaka: rujukan dicek bertahap ke Crossref, OpenAlex, dan DOAJ.",
  },
  {
    number: "03",
    title: "Sahkan",
    body: "Berkas final v3 dan Lampiran Audit baru dibuat setelah disetujui.",
  },
];

export function HomeEmptyState() {
  return (
    <section className="card-surface px-gutter-lg py-section text-center">
      <span className="mx-auto flex size-12 items-center justify-center rounded-md border border-outline-variant bg-surface-container-low">
        <IconDocument className="size-6 text-primary" />
      </span>
      <h2 className="mt-gutter-md font-serif text-headline-lg">
        Belum Ada Proyek Proposal
      </h2>
      <p className="mx-auto mt-2 max-w-[560px] text-body-md text-on-surface-variant">
        Unggah panduan hibah dan draf Word (.docx) pertama Anda untuk mulai
        memeriksa kepatuhan format, konsistensi anggaran, serta keaslian daftar
        pustaka.
      </p>
      <Link
        className="mt-gutter-lg inline-flex items-center rounded-full bg-primary px-6 py-2.5 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container"
        href="/projects/new"
      >
        Buat Proyek Pertama
      </Link>

      <div className="mt-gutter-xl grid gap-gutter-md border-t border-outline-variant pt-gutter-lg text-left md:grid-cols-3">
        {STEPS.map((step) => (
          <div
            className="rounded-md border border-outline-variant bg-surface-container-low p-gutter-md"
            key={step.number}
          >
            <p className="font-mono text-mono-sm text-on-surface-variant">
              {step.number} · {step.title.toUpperCase()}
            </p>
            <p className="mt-1 text-label-lg">{step.title}</p>
            <p className="mt-1 text-body-sm text-on-surface-variant">
              {step.body}
            </p>
          </div>
        ))}
      </div>
    </section>
  );
}

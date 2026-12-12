import Link from "next/link";

import { IconCheckCircle, IconChevronRight, IconShield } from "@/components/icons";
import { DEMO_PROJECT_ID } from "@/lib/tracking/demo";

const DEMO = process.env.NEXT_PUBLIC_TRACKING_DEMO === "1";

const CAPABILITIES = [
  "Ukur margin, huruf, dan spasi berkas Word.",
  "Cocokkan setiap rujukan ke Crossref, OpenAlex, dan DOAJ.",
  "Tandai temuan dengan halaman bukti dan tingkat keyakinan.",
];

export default function HomePage() {
  return (
    <div className="mx-auto w-full max-w-[1280px] px-page-margin py-section">
      <div className="grid gap-section lg:grid-cols-12 lg:items-center">
        <div className="lg:col-span-7">
          <p className="text-label-md uppercase tracking-[0.14em] text-on-surface-variant">
            Meja audit akademik
          </p>
          <h1 className="mt-gutter-md max-w-[720px] font-serif text-display-lg-mobile sm:text-display-lg">
            Periksa proposal hibah sebelum dikirim.
          </h1>
          <p className="mt-gutter-md max-w-[620px] text-body-lg text-on-surface-variant">
            Telisik memeriksa kepatuhan proposal terhadap panduan resmi, lalu
            memverifikasi daftar pustaka ke sumber metadata terbuka. Setiap
            tindakan permanen menunggu persetujuan Anda.
          </p>
          <div className="mt-gutter-xl flex flex-wrap items-center gap-gutter-sm">
            {DEMO ? (
              <Link
                className="inline-flex items-center gap-2 rounded-full bg-primary px-6 py-2.5 text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container"
                href={`/projects/${DEMO_PROJECT_ID}/ruang-kerja`}
              >
                Buka Proyek Demo
                <IconChevronRight className="size-4" />
              </Link>
            ) : (
              <p className="rounded-full border border-outline-variant px-5 py-2 text-label-lg text-on-surface-variant">
                Masuk untuk membuka proyek Anda.
              </p>
            )}
            <span className="text-body-sm text-on-surface-variant">
              Mode demo memakai data sintetis.
            </span>
          </div>
        </div>

        <div className="lg:col-span-5">
          <section className="card-surface p-gutter-lg">
            <div className="flex items-center gap-3">
              <span className="flex size-10 items-center justify-center rounded-md bg-secondary-container text-on-secondary-container">
                <IconShield className="size-5" />
              </span>
              <h2 className="text-title-lg">Apa yang diperiksa</h2>
            </div>
            <ul className="mt-gutter-md space-y-3">
              {CAPABILITIES.map((capability) => (
                <li className="flex gap-2 text-body-md" key={capability}>
                  <IconCheckCircle className="mt-0.5 size-4 shrink-0 text-success" />
                  <span>{capability}</span>
                </li>
              ))}
            </ul>
          </section>
          <p className="mt-gutter-md text-body-sm text-on-surface-variant">
            Hasil ini alat bantu pemeriksaan awal, bukan keputusan resmi
            lembaga pemberi hibah.
          </p>
        </div>
      </div>
    </div>
  );
}

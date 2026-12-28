import Link from "next/link";

import { StatusBadge } from "@/components/tracking/StatusBadge";
import { LANDING_FACTS, REFERENCE_STATUSES } from "@/lib/landing/content";

export function LandingHero() {
  return (
    <section
      aria-labelledby="hero-title"
      className="grid grid-cols-12 border-b border-landing-ink/20"
    >
      <div className="col-span-12 flex flex-col border-b border-landing-ink/20 px-5 py-12 md:px-8 md:py-16 lg:col-span-8 lg:border-b-0 lg:border-r lg:px-12 lg:py-20">
        <p className="text-[12px] font-bold uppercase leading-none tracking-[0.08em]">
          Pemeriksaan proposal akademik
        </p>
        <h1
          className="mt-10 max-w-[980px] text-[clamp(3.2rem,7vw,7rem)] font-bold leading-[0.88] tracking-[-0.06em]"
          id="hero-title"
        >
          Periksa proposal
          <br />
          sebelum dikirim<span className="text-landing-accent">.</span>
        </h1>
        <p className="mt-8 max-w-[580px] text-[17px] leading-[1.55] text-landing-ink/80 md:text-[19px]">
          Telisik mengukur format dari berkas Word atau PDF, memeriksa
          kepatuhan panduan dan konsistensi angka, lalu memverifikasi daftar
          pustaka ke Crossref, OpenAlex, dan DOAJ.
        </p>
        <div className="mt-10 flex flex-wrap items-center gap-x-7 gap-y-4">
          <Link
            className="inline-flex h-12 items-center justify-center bg-landing-accent px-6 text-[14px] font-bold leading-none text-white transition-colors duration-100 ease-out hover:bg-landing-ink"
            href="/daftar"
          >
            Buat akun
          </Link>
          <Link
            className="text-[14px] font-bold leading-none underline decoration-1 underline-offset-4 hover:text-landing-accent"
            href="/login?next=%2Fberanda"
          >
            Masuk
          </Link>
        </div>
        <ul className="mt-auto flex flex-wrap gap-x-8 gap-y-2 border-t border-landing-ink/20 pt-5 text-[12px] font-bold uppercase leading-[1.5] tracking-[0.06em]">
          {LANDING_FACTS.map((fact) => (
            <li key={fact}>{fact}</li>
          ))}
        </ul>
      </div>
      <aside
        aria-label="Tiga status referensi"
        className="col-span-12 flex flex-col bg-landing-paper lg:col-span-4"
      >
        <div className="flex items-end justify-between gap-4 border-b border-landing-ink/20 px-5 pb-3 pt-8 md:px-8 lg:px-10">
          <p className="max-w-[170px] pb-1 text-[12px] font-bold uppercase leading-[1.4] tracking-[0.08em]">
            Status referensi
          </p>
          <span
            aria-hidden="true"
            className="text-[clamp(6rem,12vw,9.5rem)] font-bold leading-[0.72] tracking-[-0.08em]"
          >
            01
          </span>
        </div>
        <ul className="flex flex-1 flex-col divide-y divide-landing-ink/20 px-5 md:px-8 lg:px-10">
          {REFERENCE_STATUSES.map((status) => (
            <li className="py-5" key={status.label}>
              <StatusBadge tone={status.tone}>{status.label}</StatusBadge>
              <p className="mt-2 max-w-[320px] text-[13px] leading-[1.55] text-landing-ink/75">
                {status.description}
              </p>
            </li>
          ))}
        </ul>
        <p className="border-t border-landing-ink/20 px-5 py-4 text-[12px] font-bold leading-[1.5] md:px-8 lg:px-10">
          Tidak ditemukan bukan berarti palsu.
        </p>
      </aside>
    </section>
  );
}

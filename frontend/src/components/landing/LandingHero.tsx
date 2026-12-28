import Link from "next/link";

import { LandingWorkbench } from "@/components/landing/LandingWorkbench";

export function LandingHero() {
  return (
    <section
      aria-labelledby="hero-title"
      className="border-b border-landing-line pb-14 pt-10 md:pb-16 md:pt-14 lg:pb-[88px] lg:pt-[72px]"
    >
      <div className="mx-auto max-w-[1200px] px-5 md:px-7 lg:px-8">
        <div className="mb-9 max-w-[820px] md:mb-11 lg:mb-14">
          <h1
            className="mb-6 font-landing-display text-[2.35rem] font-extrabold leading-[1.03] tracking-[-0.04em] text-landing-ink md:text-[3.1rem] lg:text-[clamp(2.75rem,6vw,4.75rem)]"
            id="hero-title"
          >
            Periksa proposal sebelum dikirim
            <span className="text-landing-cobalt">.</span>
          </h1>
          <p className="mb-8 max-w-[580px] text-base leading-[1.65] text-landing-muted">
            Ukur format Word atau PDF, uji kepatuhan panduan dan konsistensi
            angka, lalu verifikasi daftar pustaka ke Crossref, OpenAlex, dan
            DOAJ.
          </p>
          <Link
            className="inline-flex items-center justify-center rounded-md bg-landing-cobalt px-7 py-3.5 text-base font-semibold text-white transition-colors duration-200 hover:bg-landing-cobalt-hover active:translate-y-px"
            href="/daftar"
          >
            Buat akun
          </Link>
        </div>

        <LandingWorkbench />
      </div>
    </section>
  );
}

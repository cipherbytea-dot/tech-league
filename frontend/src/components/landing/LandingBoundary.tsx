import Link from "next/link";

import { PrivacyDialog } from "@/components/layout/PrivacyDialog";
import { LANDING_BOUNDARIES } from "@/lib/landing/content";

const PRIVACY_TRIGGER_CLASS =
  "inline-flex min-h-6 items-center text-[13px] font-bold leading-[1.5] text-landing-ink underline decoration-1 underline-offset-4 transition-colors duration-100 ease-out hover:text-landing-accent";

export function LandingBoundary() {
  return (
    <section
      aria-labelledby="batas-klaim-title"
      className="scroll-mt-16"
      id="batas-klaim"
    >
      <div className="grid grid-cols-12">
        <div className="col-span-12 border-b border-landing-ink/20 px-5 py-12 md:px-8 lg:col-span-7 lg:border-b-0 lg:border-r lg:px-12 lg:py-16">
          <p className="text-[12px] font-bold leading-none tracking-[0.08em]">
            04
          </p>
          <h2
            className="mt-5 text-[clamp(2.4rem,5.2vw,5.5rem)] font-bold leading-[0.9] tracking-[-0.06em]"
            id="batas-klaim-title"
          >
            Tidak ditemukan
            <br />
            bukan berarti palsu<span className="text-landing-accent">.</span>
          </h2>
          <p className="mt-8 max-w-[540px] text-[17px] leading-[1.55] text-landing-ink/75">
            Telisik adalah alat bantu pemeriksaan awal. Keputusan resmi tetap
            berada pada pemberi dana atau lembaga berwenang.
          </p>
        </div>
        <div className="col-span-12 flex flex-col lg:col-span-5">
          <ol className="flex-1 divide-y divide-landing-ink/20 px-5 md:px-8 lg:px-10">
            {LANDING_BOUNDARIES.map((boundary) => (
              <li className="py-6" key={boundary.title}>
                <h3 className="text-[15px] font-bold uppercase leading-[1.3] tracking-[0.02em]">
                  {boundary.title}
                </h3>
                <p className="mt-2 text-[14px] leading-[1.6] text-landing-ink/75">
                  {boundary.summary}
                </p>
              </li>
            ))}
          </ol>
          <div className="flex flex-wrap items-center justify-between gap-4 border-t border-landing-ink/20 px-5 py-5 md:px-8 lg:px-10">
            <PrivacyDialog
              className={PRIVACY_TRIGGER_CLASS}
              label="Kebijakan privasi dan masa simpan"
            />
            <Link
              className="text-[13px] font-bold leading-[1.5] underline decoration-1 underline-offset-4 hover:text-landing-accent"
              href="/daftar"
            >
              Buat akun
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}

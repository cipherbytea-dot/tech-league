import Link from "next/link";

import { PrivacyDialog } from "@/components/layout/PrivacyDialog";
import { LANDING_BOUNDARIES } from "@/lib/landing/content";

const PRIVACY_TRIGGER_CLASS =
  "inline-flex min-h-6 items-center border-b border-landing-ink pb-0.5 text-left text-sm font-semibold text-landing-ink transition-colors duration-200 hover:border-landing-cobalt hover:text-landing-cobalt";

const CTA_CLASS =
  "inline-flex items-center justify-center rounded-md bg-landing-cobalt px-5 py-[11px] text-sm font-semibold text-white transition-colors duration-200 hover:bg-landing-cobalt-hover active:translate-y-px max-[640px]:w-full";

const HEADING_CLASS =
  "mb-5 font-landing-display text-[1.9rem] font-extrabold leading-[1.12] tracking-[-0.03em] text-landing-ink md:text-[clamp(2rem,3.2vw,2.75rem)]";

export function LandingBoundary() {
  return (
    <section
      aria-labelledby="batas-klaim-title"
      className="scroll-mt-20 py-14 md:py-[72px] lg:py-24"
      id="batas-klaim"
    >
      <div className="mx-auto max-w-[1200px] px-5 md:px-7 lg:px-8">
        <div className="grid grid-cols-1 gap-8 md:gap-10 lg:grid-cols-[1.05fr_1fr] lg:gap-16">
          <div>
            <h2 className={HEADING_CLASS} id="batas-klaim-title">
              Tidak ditemukan bukan berarti palsu
              <span className="text-landing-cobalt">.</span>
            </h2>
            <p className="max-w-[560px] text-base leading-[1.65] text-landing-muted">
              Telisik adalah alat bantu pemeriksaan awal. Keputusan resmi tetap
              berada pada pemberi dana atau lembaga berwenang.
            </p>
          </div>

          <div>
            <div className="border-t border-landing-line">
              {LANDING_BOUNDARIES.map((boundary) => (
                <div
                  className="border-b border-landing-line py-7"
                  key={boundary.title}
                >
                  <h3 className="mb-2 font-landing-display text-base font-bold text-landing-ink">
                    {boundary.title}
                  </h3>
                  <p className="text-sm leading-[1.65] text-landing-muted">
                    {boundary.summary}
                  </p>
                </div>
              ))}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-5 pt-7 max-[640px]:flex-col max-[640px]:items-stretch">
              <PrivacyDialog
                className={PRIVACY_TRIGGER_CLASS}
                label="Kebijakan privasi dan masa simpan"
              />
              <Link className={CTA_CLASS} href="/daftar">
                Buat akun
              </Link>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

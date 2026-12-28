import { LANDING_CHECKS } from "@/lib/landing/content";

const HEADING_CLASS =
  "font-landing-display text-[1.9rem] font-extrabold leading-[1.12] tracking-[-0.03em] text-landing-ink md:text-[clamp(2rem,3.2vw,2.75rem)]";

const ROW_CLASS =
  "grid grid-cols-1 gap-2.5 border-b border-landing-line py-6 md:grid-cols-[220px_1fr] md:gap-x-6 md:gap-y-2 md:py-[26px] lg:grid-cols-[110px_300px_1fr] lg:gap-8 lg:py-8";

export function LandingChecks() {
  return (
    <section
      aria-labelledby="pemeriksaan-title"
      className="scroll-mt-20 py-14 md:py-[72px] lg:py-24"
      id="pemeriksaan"
    >
      <div className="mx-auto max-w-[1200px] px-5 md:px-7 lg:px-8">
        <div className="grid grid-cols-1 items-end gap-4 border-b border-landing-line pb-7 md:gap-5 md:pb-9 lg:grid-cols-[1fr_1.2fr] lg:gap-12 lg:pb-12">
          <h2 className={HEADING_CLASS} id="pemeriksaan-title">
            Yang diperiksa<span className="text-landing-cobalt">.</span>
          </h2>
          <p className="max-w-[560px] text-base leading-[1.65] text-landing-muted">
            Dari berkas asli sampai paket final: lima lapis pemeriksaan yang
            dapat ditelusuri kembali ke halaman panduan dan halaman draf.
          </p>
        </div>

        <div>
          {LANDING_CHECKS.map((check) => (
            <div className={ROW_CLASS} key={check.folio}>
              <div className="font-landing-display text-2xl font-bold leading-none text-landing-cobalt tabular-nums md:col-start-1 md:row-start-1 lg:col-auto lg:row-auto lg:text-[28px]">
                {check.folio}
              </div>
              <h3 className="font-landing-display text-[19px] font-bold leading-[1.3] text-landing-ink md:col-start-1 md:row-start-2 lg:col-auto lg:row-auto">
                {check.title}
              </h3>
              <p className="max-w-[620px] text-base leading-[1.65] text-landing-muted md:col-start-2 md:row-start-1 md:row-span-2 md:self-center lg:col-auto lg:row-auto lg:max-w-none lg:self-auto">
                {check.summary}
              </p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

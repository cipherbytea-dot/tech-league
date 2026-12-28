import { LANDING_CHECKS } from "@/lib/landing/content";

export function LandingChecks() {
  return (
    <section
      aria-labelledby="pemeriksaan-title"
      className="scroll-mt-16 border-b border-landing-ink/20"
      id="pemeriksaan"
    >
      <div className="grid grid-cols-12 border-b border-landing-ink/20">
        <div className="col-span-12 border-b border-landing-ink/20 px-5 py-10 md:col-span-4 md:border-b-0 md:border-r md:px-8 lg:px-12 lg:py-14">
          <p className="text-[12px] font-bold leading-none tracking-[0.08em]">
            02
          </p>
          <h2
            className="mt-5 text-[clamp(2.6rem,4.5vw,4.75rem)] font-bold leading-[0.9] tracking-[-0.055em]"
            id="pemeriksaan-title"
          >
            Yang diperiksa<span className="text-landing-accent">.</span>
          </h2>
        </div>
        <div className="col-span-12 flex items-end px-5 py-8 md:col-span-8 md:px-8 lg:px-12">
          <p className="max-w-[640px] text-[17px] leading-[1.55] text-landing-ink/75">
            Dari berkas asli sampai paket final: lima lapis pemeriksaan yang
            dapat ditelusuri kembali ke halaman panduan dan halaman draf.
          </p>
        </div>
      </div>
      <ol>
        {LANDING_CHECKS.map((check) => (
          <li
            className="grid grid-cols-12 border-b border-landing-ink/20 last:border-b-0"
            key={check.folio}
          >
            <div className="col-span-3 border-r border-landing-ink/20 px-5 py-6 md:col-span-2 md:px-8 lg:px-12">
              <span
                aria-hidden="true"
                className="text-[clamp(2.4rem,4vw,4rem)] font-bold leading-none tracking-[-0.06em] text-landing-accent"
              >
                {check.folio}
              </span>
            </div>
            <div className="col-span-9 border-r border-landing-ink/20 px-5 py-6 md:col-span-4 md:px-8 lg:px-10 lg:py-8">
              <h3 className="text-[clamp(1.35rem,2vw,1.9rem)] font-bold leading-[1.05] tracking-[-0.035em]">
                {check.title}
              </h3>
            </div>
            <div className="col-span-12 border-t border-landing-ink/20 px-5 py-5 md:col-span-6 md:border-t-0 md:px-8 lg:px-12 lg:py-8">
              <p className="max-w-[560px] text-[15px] leading-[1.6] text-landing-ink/75">
                {check.summary}
              </p>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}

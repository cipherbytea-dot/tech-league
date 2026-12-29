import { LANDING_WORKFLOW } from "@/lib/landing/content";

export function LandingWorkflow() {
  return (
    <section
      aria-labelledby="cara-kerja-title"
      className="scroll-mt-20 bg-landing-cobalt py-14 text-white md:py-[72px] lg:py-24"
      id="cara-kerja"
    >
      <div className="mx-auto max-w-[1200px] px-5 md:px-7 lg:px-8">
        <div className="grid grid-cols-1 items-end gap-4 border-b border-white/25 pb-7 md:gap-5 md:pb-9 lg:grid-cols-[1fr_1.2fr] lg:gap-12 lg:pb-14">
          <h2
            className="font-landing-display text-[1.9rem] font-extrabold leading-[1.12] tracking-[-0.03em] text-white md:text-[clamp(2rem,3.2vw,2.75rem)]"
            id="cara-kerja-title"
          >
            Cara kerja.
          </h2>
          <p className="max-w-[560px] text-base leading-[1.65] text-white/[0.88]">
            Agen bekerja menjalankan alat pemeriksaan sampai selesai. Anda
            menerima temuan yang menyebut aturan, halaman bukti, dan tingkat
            keyakinannya.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4">
          {LANDING_WORKFLOW.map((step) => (
            <div className="landing-step" key={step.folio}>
              <div className="mb-6 font-landing-display text-[36px] font-bold leading-none text-white/[0.42] tabular-nums">
                {step.folio}
              </div>
              <h3 className="mb-3 font-landing-display text-lg font-bold leading-[1.3] text-white">
                {step.title}
              </h3>
              <p className="text-sm leading-[1.6] text-white/[0.88]">
                {step.summary}
              </p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

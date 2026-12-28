import { LANDING_WORKFLOW } from "@/lib/landing/content";

const CELL_BORDERS = [
  "border-b border-white/30 md:border-r lg:border-b-0 lg:border-r",
  "border-b border-white/30 lg:border-b-0 lg:border-r",
  "border-b border-white/30 md:border-b-0 md:border-r lg:border-r",
  "border-b border-white/30 md:border-b-0 lg:border-b-0",
];

export function LandingWorkflow() {
  return (
    <section
      aria-labelledby="cara-kerja-title"
      className="scroll-mt-16 bg-landing-accent text-white"
      id="cara-kerja"
    >
      <div className="grid grid-cols-12 border-b border-white/30">
        <div className="col-span-12 border-b border-white/30 px-5 py-10 md:col-span-4 md:border-b-0 md:border-r md:px-8 lg:px-12 lg:py-14">
          <p className="text-[12px] font-bold leading-none tracking-[0.08em]">
            03
          </p>
          <h2
            className="mt-5 text-[clamp(2.6rem,4.5vw,4.75rem)] font-bold leading-[0.9] tracking-[-0.055em]"
            id="cara-kerja-title"
          >
            Cara kerja.
          </h2>
        </div>
        <div className="col-span-12 flex items-end px-5 py-8 md:col-span-8 md:px-8 lg:px-12">
          <p className="max-w-[640px] text-[17px] leading-[1.55] text-white/85">
            Agen bekerja menjalankan alat pemeriksaan sampai selesai. Anda
            menerima temuan yang menyebut aturan, halaman bukti, dan tingkat
            keyakinannya.
          </p>
        </div>
      </div>
      <ol className="grid grid-cols-12">
        {LANDING_WORKFLOW.map((step, index) => (
          <li
            className={`col-span-12 px-5 py-8 md:col-span-6 md:px-8 lg:col-span-3 lg:px-10 lg:py-10 ${CELL_BORDERS[index]}`}
            key={step.folio}
          >
            <span
              aria-hidden="true"
              className="block text-[clamp(2.4rem,4vw,3.75rem)] font-bold leading-none tracking-[-0.06em] text-white/45"
            >
              {step.folio}
            </span>
            <h3 className="mt-8 text-[22px] font-bold leading-[1.1] tracking-[-0.03em] lg:mt-14">
              {step.title}
            </h3>
            <p className="mt-3 text-[14px] leading-[1.6] text-white/80">
              {step.summary}
            </p>
          </li>
        ))}
      </ol>
    </section>
  );
}

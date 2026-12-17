import type { AppendixData } from "@/lib/history/model";

import { AppendixChanges } from "./AppendixChanges";
import { AppendixCompliance } from "./AppendixCompliance";
import { AppendixIdentity } from "./AppendixIdentity";

interface AppendixPaperProps {
  appendix: AppendixData;
}

export function AppendixPaper({ appendix }: AppendixPaperProps) {
  return (
    <article className="mx-auto w-full max-w-[1120px] rounded-lg border border-outline-variant bg-surface-container-lowest p-5 shadow-sm print:border-0 print:shadow-none sm:p-8">
      <header className="flex flex-col gap-3 border-b-2 border-on-surface pb-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex items-start gap-3">
          <span className="flex size-9 shrink-0 items-center justify-center rounded-md bg-primary text-label-lg font-bold text-on-primary">
            T
          </span>
          <div>
            <p className="font-serif text-title-lg font-semibold text-on-surface">
              Telisik — Lampiran Riwayat Audit
            </p>
            <p className="mt-0.5 font-mono text-mono-sm text-on-surface-variant">
              {appendix.filename} · Halaman 1 dari 1
            </p>
          </div>
        </div>
        <div className="text-left font-mono text-mono-sm text-on-surface-variant sm:text-right">
          <p>ID: {appendix.id}</p>
          <p>{appendix.generatedLabel}</p>
        </div>
      </header>

      <AppendixIdentity appendix={appendix} />
      <AppendixCompliance cards={appendix.complianceCards} />
      <AppendixChanges changes={appendix.changes} />

      <section className="mt-5 grid gap-3 border-t border-outline-variant pt-4 sm:grid-cols-2">
        {appendix.signatures.map((signature) => (
          <div
            className="rounded-md border border-outline-variant bg-surface-container-low px-3 py-2"
            key={signature.role}
          >
            <p className="font-mono text-mono-sm text-on-surface-variant">
              {signature.role}
            </p>
            <p className="mt-1 text-body-sm font-semibold text-on-surface">
              {signature.name}
            </p>
            <p className="mt-0.5 font-mono text-mono-sm text-on-surface-variant">
              {signature.dateLabel}
            </p>
          </div>
        ))}
      </section>

      <p className="mt-5 border-t border-outline-variant pt-4 text-body-sm text-on-surface-variant">
        {appendix.disclaimer}
      </p>
    </article>
  );
}

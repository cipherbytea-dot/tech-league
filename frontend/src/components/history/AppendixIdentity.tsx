import { IconCheckCircle } from "@/components/icons";
import { StatusBadge } from "@/components/tracking/StatusBadge";
import type { AppendixData } from "@/lib/history/model";

interface AppendixIdentityProps {
  appendix: AppendixData;
}

export function AppendixIdentity({ appendix }: AppendixIdentityProps) {
  return (
    <section className="mt-5 rounded-lg border border-outline-variant bg-surface-container-low p-4">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <p className="font-mono text-mono-sm uppercase tracking-[0.4px] text-on-surface-variant">
          Identitas Proposal
        </p>
        <StatusBadge tone={appendix.statusTone}>
          <IconCheckCircle className="size-3.5" />
          {appendix.statusLabel}
        </StatusBadge>
      </div>
      <h2 className="mt-2 font-serif text-headline-sm font-semibold text-on-surface">
        {appendix.projectTitle}
      </h2>
      <dl className="mt-4 grid gap-3 border-t border-outline-variant pt-3 sm:grid-cols-2">
        <div>
          <dt className="font-mono text-mono-sm text-on-surface-variant">Skema Hibah</dt>
          <dd className="text-body-sm font-semibold text-on-surface">
            {appendix.schemeName}
          </dd>
        </div>
        <div>
          <dt className="font-mono text-mono-sm text-on-surface-variant">Berkas Diukur</dt>
          <dd className="text-body-sm font-semibold text-on-surface">
            {appendix.complianceCards[0]?.value ?? "—"}
          </dd>
        </div>
        <div>
          <dt className="font-mono text-mono-sm text-on-surface-variant">Pengusul</dt>
          <dd className="text-body-sm font-semibold text-on-surface">
            {appendix.pengusulName}
          </dd>
        </div>
        <div>
          <dt className="font-mono text-mono-sm text-on-surface-variant">Peninjau</dt>
          <dd className="text-body-sm font-semibold text-on-surface">
            {appendix.peninjauName}
          </dd>
        </div>
      </dl>
    </section>
  );
}

import { StatusBadge } from "@/components/tracking/StatusBadge";
import type { ApprovalGateData } from "@/lib/approvals/model";

interface Gate2TerminalCardProps {
  data: ApprovalGateData;
}

export function Gate2TerminalCard({ data }: Gate2TerminalCardProps) {
  if (data.gate2Authorized) {
    return (
      <section className="card-surface border-success p-gutter-md sm:p-gutter-lg">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-label-lg text-on-surface">2. Otorisasi Peninjau</h2>
          <StatusBadge tone="success">Selesai diotorisasi</StatusBadge>
        </div>
        <p className="mt-2 text-body-sm text-on-surface-variant">
          {data.peninjauName} telah mengesahkan pembuatan berkas final{" "}
          {data.nextVersion}
          {data.gate2AuthorizedLabel
            ? ` pada ${data.gate2AuthorizedLabel}`
            : ""}
          .
        </p>
      </section>
    );
  }

  return (
    <section className="card-surface border-error p-gutter-md sm:p-gutter-lg">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-label-lg text-on-surface">2. Otorisasi Peninjau</h2>
        <StatusBadge tone="error">Ditolak Peninjau</StatusBadge>
      </div>
      <p className="mt-2 text-body-sm text-on-surface-variant">
        {data.peninjauName} menolak pengiriman berkas final {data.nextVersion}.
        Berkas tidak dikirim.
      </p>
    </section>
  );
}

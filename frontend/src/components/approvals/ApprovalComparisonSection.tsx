import {
  canUploadEndorsement,
  initialDecision,
  isDecisionsEditable,
  listSummary,
  type ApprovalData,
} from "@/lib/approvals/model";
import type { ApprovalController } from "@/lib/approvals/useApprovalGate";

import { EndorsementCard } from "./EndorsementCard";
import { FindingComparisonCard } from "./FindingComparisonCard";

interface ApprovalComparisonSectionProps {
  data: ApprovalData;
  controller: ApprovalController;
  onOpenEdit: (findingId: string) => void;
  onOpenUpload: () => void;
}

export function ApprovalComparisonSection({
  data,
  controller,
  onOpenEdit,
  onOpenUpload,
}: ApprovalComparisonSectionProps) {
  const editable = isDecisionsEditable(data);

  return (
    <section className="min-w-0">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="font-serif text-headline-md text-on-surface">
          Daftar Perubahan &amp; Perbandingan Berkas
        </h2>
        <p className="font-mono text-mono-sm tabular-nums text-on-surface-variant">
          {listSummary(data).text}
        </p>
      </div>

      <div className="mt-gutter-md space-y-gutter-md">
        {data.findings.length === 0 ? (
          <div className="card-surface p-gutter-md text-body-sm text-on-surface-variant">
            {data.pendingApproval
              ? "Tidak ada temuan terbuka pada pemeriksaan ini."
              : data.runStatus === "completed"
                ? "Pemeriksaan selesai tanpa temuan pada run ini."
                : "Tidak ada temuan yang dapat ditampilkan untuk status run ini."}
          </div>
        ) : (
          data.findings.map((finding) => (
            <FindingComparisonCard
              editable={editable}
              finding={finding}
              key={finding.id}
              onOpenDialog={onOpenEdit}
              onToggle={controller.toggleAccepted}
              state={data.decisions[finding.id] ?? initialDecision()}
            />
          ))
        )}

        <EndorsementCard
          busy={controller.uploading}
          canUpload={canUploadEndorsement(data)}
          data={data}
          onOpenUpload={onOpenUpload}
        />
      </div>
    </section>
  );
}

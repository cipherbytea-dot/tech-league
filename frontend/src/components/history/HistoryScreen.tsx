import type { MonitoringAlertItem } from "@/lib/api/types";
import type { AuditSummary } from "@/lib/history/audit";
import type { MonitoringReferenceRow } from "@/lib/history/monitoring";
import type { OwnerCapabilities } from "@/lib/history/permissions";
import type { VersionProgress } from "@/lib/history/progress";
import type { HistorySummary } from "@/lib/history/summary";

import { AuditSection } from "./AuditSection";
import { HistoryHeader } from "./HistoryHeader";
import { HistorySummaryCards } from "./HistorySummaryCards";
import { MonitoringSection } from "./MonitoringSection";
import { VersionTimeline } from "./VersionTimeline";

interface HistoryScreenProps {
  projectId: string;
  projectTitle: string;
  schemeName: string;
  summary: HistorySummary;
  progress: VersionProgress[];
  monitoringRows: MonitoringReferenceRow[];
  alerts: MonitoringAlertItem[];
  auditEntries: AuditSummary[];
  capabilities: OwnerCapabilities;
  retentionLabel: string;
  pending: string | null;
  onDownloadPdf: () => void;
  onDownloadRevision: () => void;
  onRunMonitoring: () => void;
  onAcknowledgeAlert: (alertId: string) => void;
  onDelete: () => void;
}

export function HistoryScreen({
  projectId,
  projectTitle,
  schemeName,
  summary,
  progress,
  monitoringRows,
  alerts,
  auditEntries,
  capabilities,
  retentionLabel,
  pending,
  onDownloadPdf,
  onDownloadRevision,
  onRunMonitoring,
  onAcknowledgeAlert,
  onDelete,
}: HistoryScreenProps) {
  return (
    <div className="mx-auto w-full max-w-[1280px] overflow-x-hidden px-page-margin py-gutter-xl">
      <HistoryHeader
        onDownloadPdf={onDownloadPdf}
        onDownloadRevision={onDownloadRevision}
        pending={pending}
        projectTitle={projectTitle}
        schemeName={schemeName}
        summary={summary}
      />
      <div className="mt-gutter-xl space-y-section">
        <HistorySummaryCards retentionLabel={retentionLabel} summary={summary} />
        {capabilities.canDeleteProject ? null : (
          <p className="rounded-md border border-outline-variant bg-surface-container-low px-4 py-3 text-body-sm text-on-surface-variant">
            Peninjau memiliki akses baca-saja. Penghapusan data hanya dapat dilakukan pengusul.
          </p>
        )}
        <VersionTimeline progress={progress} projectId={projectId} />
        <MonitoringSection
          alerts={alerts}
          canAcknowledge={capabilities.canAcknowledgeAlert}
          canRun={capabilities.canRunMonitoring}
          onAcknowledge={onAcknowledgeAlert}
          onRun={onRunMonitoring}
          pending={pending}
          rows={monitoringRows}
        />
        <AuditSection
          canDelete={capabilities.canDeleteProject}
          entries={auditEntries}
          onDelete={onDelete}
        />
      </div>
      <p className="mt-gutter-xl border-t border-outline-variant pt-4 text-body-sm text-on-surface-variant">
        Hasil Telisik adalah alat bantu pemeriksaan awal, bukan keputusan resmi lembaga pemberi proposal.
      </p>
    </div>
  );
}

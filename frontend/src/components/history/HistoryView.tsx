"use client";

import { useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { ConfirmDeleteDialog } from "@/components/history/ConfirmDeleteDialog";
import { HistoryErrorNotice } from "@/components/history/HistoryErrorNotice";
import { HistoryLoadState } from "@/components/history/HistoryLoadState";
import { HistoryScreen } from "@/components/history/HistoryScreen";
import { APP_HOME_PATH } from "@/lib/auth/guards";
import { summarizeAuditEntries } from "@/lib/history/audit";
import { DEMO_HISTORY_NOW } from "@/lib/history/demo";
import { joinMonitoringReferences } from "@/lib/history/monitoring";
import { ownerCapabilities } from "@/lib/history/permissions";
import { buildVersionProgress } from "@/lib/history/progress";
import { retentionLabel, summarizeHistory } from "@/lib/history/summary";
import { useHistoryActions } from "@/lib/history/useHistoryActions";
import { useHistoryData } from "@/lib/history/useHistoryData";
interface HistoryViewProps {
  projectId: string;
  demo: boolean;
}

export function HistoryView({ projectId, demo }: HistoryViewProps) {
  const router = useRouter();
  const controller = useHistoryData(projectId, demo);
  const actions = useHistoryActions(demo);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const data = controller.data;

  const summary = useMemo(
    () => (data ? summarizeHistory(data, demo ? DEMO_HISTORY_NOW : new Date()) : null),
    [data, demo],
  );
  const progress = useMemo(() => (data ? buildVersionProgress(data.runs) : []), [data]);
  const monitoringRows = useMemo(
    () =>
      data ? joinMonitoringReferences(data.monitoring.jobs, data.references) : [],
    [data],
  );
  const auditEntries = useMemo(
    () => (data ? summarizeAuditEntries(data.audit) : []),
    [data],
  );

  if (controller.loading || controller.error || !data || !summary) {
    return (
      <HistoryLoadState
        error={controller.error}
        loading={controller.loading}
        onRetry={controller.reload}
      />
    );
  }

  const capabilities = ownerCapabilities(data.role);
  const report = summary.reportArtifact;
  const finalRun = summary.finalRun;

  async function handleDelete() {
    try {
      const outcome = await actions.removeProject(projectId);
      setDeleteOpen(false);
      if (outcome === "deleted") {
        router.replace(`${APP_HOME_PATH}?dihapus=1`);
      }
    } catch {
      // Pesan galat Already ditampilkan oleh pengendali aksi.
      setDeleteOpen(false);
    }
  }

  return (
    <>
      <HistoryScreen
        alerts={data.monitoring.alerts}
        auditEntries={auditEntries}
        capabilities={capabilities}
        monitoringRows={monitoringRows}
        onAcknowledgeAlert={(alertId) => {
          void actions.acknowledgeAlert(alertId).then(controller.reload);
        }}
        onDelete={() => setDeleteOpen(true)}
        onDownloadPdf={() => {
          if (report) {
            void actions.downloadPdf(report.id);
          }
        }}
        onDownloadRevision={() => {
          if (finalRun?.revision_id) {
            void actions.downloadRevision(
              finalRun.revision_id,
              finalRun.filename ?? "revisi.docx",
            );
          }
        }}
        onRunMonitoring={() => {
          void actions.runMonitoring(projectId).then(controller.reload);
        }}
        pending={actions.pending}
        progress={progress}
        projectId={projectId}
        projectTitle={data.project.title}
        retentionLabel={retentionLabel(summary)}
        schemeName={data.project.scheme_name}
        summary={summary}
      />
      <HistoryErrorNotice message={actions.error ?? actions.notice} tone={actions.error ? "error" : "info"} />
      <ConfirmDeleteDialog
        onClose={() => setDeleteOpen(false)}
        onConfirm={() => {
          void handleDelete();
        }}
        open={deleteOpen}
        pending={actions.pending === "delete"}
      />
    </>
  );
}

"use client";

import type { HistoryController } from "@/lib/history/useHistory";
import type { HistoryScenario } from "@/lib/history/model";

import { AuditSection } from "./AuditSection";
import { DeleteProjectModal } from "./DeleteProjectModal";
import { HistoryHeading } from "./HistoryHeading";
import { HistoryNotices } from "./HistoryNotices";
import { MonitoringSection } from "./MonitoringSection";
import { SummaryCards } from "./SummaryCards";
import { VersionTimeline } from "./VersionTimeline";

interface HistoryScreenProps {
  controller: HistoryController;
  projectId: string;
  scenario: HistoryScenario | null;
  downloading: boolean;
}

export function HistoryScreen({
  controller,
  projectId,
  scenario,
  downloading,
}: HistoryScreenProps) {
  const data = controller.data;
  if (!data) {
    return null;
  }
  return (
    <div className="mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl">
      <HistoryHeading
        data={data}
        downloading={downloading}
        onDownloadFinal={() => {
          void controller.downloadFinal();
        }}
        projectId={projectId}
        scenario={scenario}
      />
      <HistoryNotices
        notice={controller.notice}
        onDismiss={controller.clearNotice}
      />
      <SummaryCards cards={data.summaryCards} />
      <VersionTimeline
        onDownloadFinal={() => {
          void controller.downloadFinal();
        }}
        projectId={projectId}
        scenario={scenario}
        versions={data.versions}
      />
      <MonitoringSection
        acknowledging={controller.acknowledging}
        monitoring={data.monitoring}
        onAcknowledge={(alertId) => {
          void controller.acknowledgeAlert(alertId);
        }}
        onRunNow={() => {
          void controller.runMonitoringNow();
        }}
        running={controller.runningMonitoring}
      />
      <AuditSection
        canManage={data.canManage}
        entries={data.audit}
        notice={data.auditNotice}
        onOpenDelete={controller.openDelete}
      />
      {controller.deleteOpen ? (
        <DeleteProjectModal
          busy={controller.deleting}
          data={data}
          onClose={controller.closeDelete}
          onConfirm={(confirmed) => {
            void controller.confirmDelete(confirmed);
          }}
        />
      ) : null}
    </div>
  );
}

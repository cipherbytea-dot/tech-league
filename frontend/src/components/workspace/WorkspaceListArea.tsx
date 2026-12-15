import type { AuditWorkspaceController } from "@/lib/workspace/useAuditWorkspace";

import { FindingList } from "./FindingList";
import { ReferenceList } from "./ReferenceList";
import {
  WorkspacePanelEmpty,
  WorkspacePanelError,
  WorkspacePanelLoading,
} from "./WorkspacePanelState";

interface WorkspaceListAreaProps {
  workspace: AuditWorkspaceController;
}

export function FindingListArea({ workspace }: WorkspaceListAreaProps) {
  if (workspace.findingsLoading) {
    return <WorkspacePanelLoading message="Memuat temuan..." />;
  }
  if (workspace.findingsError) {
    return (
      <WorkspacePanelError
        message={workspace.findingsError}
        onRetry={workspace.retry}
      />
    );
  }
  if (workspace.findings.length === 0) {
    return (
      <WorkspacePanelEmpty message="Belum ada temuan untuk pemeriksaan ini." />
    );
  }
  return (
    <FindingList
      groups={workspace.findingGroups}
      onSelect={workspace.selectFinding}
      selectedId={workspace.selectedFinding?.id ?? null}
    />
  );
}

export function ReferenceListArea({ workspace }: WorkspaceListAreaProps) {
  if (workspace.referencesLoading) {
    return <WorkspacePanelLoading message="Memuat daftar pustaka..." />;
  }
  if (workspace.referencesError) {
    return (
      <WorkspacePanelError
        message={workspace.referencesError}
        onRetry={workspace.retry}
      />
    );
  }
  if (workspace.visibleReferences.length === 0) {
    return (
      <WorkspacePanelEmpty message="Belum ada daftar pustaka untuk proyek ini." />
    );
  }
  return (
    <ReferenceList
      footer={workspace.referenceFooter}
      onSelect={workspace.selectReference}
      selectedId={workspace.selectedReference?.reference.id ?? null}
      views={workspace.visibleReferences}
    />
  );
}

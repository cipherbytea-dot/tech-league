import type { FindingView } from "@/lib/workspace/model";
import type { AuditWorkspaceController } from "@/lib/workspace/useAuditWorkspace";

import { FindingDetailCard } from "./FindingDetailCard";
import { ReferenceDetailCard } from "./ReferenceDetailCard";

interface AuditAreaProps {
  workspace: AuditWorkspaceController;
}

interface FindingDetailAreaProps extends AuditAreaProps {
  onOpenRevision: (finding: FindingView) => void;
}

export function FindingDetailArea({
  workspace,
  onOpenRevision,
}: FindingDetailAreaProps) {
  if (workspace.findingsLoading || workspace.findingsError) {
    return null;
  }
  if (!workspace.selectedFinding) {
    return null;
  }
  return (
    <FindingDetailCard
      finding={workspace.selectedFinding}
      isMarked={Boolean(
        workspace.markedRevisions[workspace.selectedFinding.id],
      )}
      onOpenRevision={onOpenRevision}
    />
  );
}

export function ReferenceDetailArea({ workspace }: AuditAreaProps) {
  if (workspace.referencesLoading || workspace.referencesError) {
    return null;
  }
  if (!workspace.selectedReference) {
    return null;
  }
  return (
    <ReferenceDetailCard
      attemptsLoading={workspace.attemptsLoading}
      chosen={workspace.selectedReferenceChosen}
      chips={workspace.selectedReferenceChips}
      onChoose={workspace.chooseReplacement}
      view={workspace.selectedReference}
    />
  );
}

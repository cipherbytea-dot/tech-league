import type { ChatController } from "@/lib/workspace/chat";
import type {
  FindingView,
  WorkspaceViewMode,
} from "@/lib/workspace/model";
import type { AuditWorkspaceController } from "@/lib/workspace/useAuditWorkspace";

import { ChatPanel } from "./ChatPanel";
import { WorkspaceCard } from "./WorkspaceCard";
import { WorkspaceResults } from "./WorkspaceResults";

interface AuditWorkspaceBodyProps {
  activeView: WorkspaceViewMode;
  chat: ChatController;
  onOpenRevision: (finding: FindingView) => void;
  onViewChange: (view: WorkspaceViewMode) => void;
  workspace: AuditWorkspaceController;
}

function chatStatus(chat: ChatController): string {
  if (chat.loading) {
    return "Memuat...";
  }
  if (chat.sending || chat.starting) {
    return "Memproses...";
  }
  return "Siap";
}

export function AuditWorkspaceBody({
  activeView,
  chat,
  onOpenRevision,
  onViewChange,
  workspace,
}: AuditWorkspaceBodyProps) {
  return (
    <WorkspaceCard
      activeView={activeView}
      meta={activeView === "percakapan" ? chatStatus(chat) : null}
      onViewChange={onViewChange}
    >
      {activeView === "percakapan" ? (
        <ChatPanel chat={chat} />
      ) : (
        <WorkspaceResults
          onOpenRevision={onOpenRevision}
          workspace={workspace}
        />
      )}
    </WorkspaceCard>
  );
}

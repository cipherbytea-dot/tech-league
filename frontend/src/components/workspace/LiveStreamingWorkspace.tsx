import type { ProjectDetail } from "@/lib/api/types";
import { RunHeaderActions } from "@/components/tracking/RunHeaderActions";
import { RunStatusBadge } from "@/components/tracking/RunStatusBadge";
import { ProjectHeading } from "@/components/workspace/ProjectHeading";
import type { ChatController } from "@/lib/workspace/chat";
import type { WorkspaceViewMode } from "@/lib/workspace/model";
import type { TrackingState } from "@/lib/tracking/reducer";

import { StreamingWorkspaceBody } from "./StreamingWorkspaceBody";

interface LiveStreamingWorkspaceProps {
  active: boolean;
  chat: ChatController;
  onCancel: () => Promise<void>;
  onRetry: () => void;
  onViewChange: (view: WorkspaceViewMode) => void;
  project: ProjectDetail | null;
  projectId: string;
  state: TrackingState;
  terminal: boolean;
  view: WorkspaceViewMode;
}

export function LiveStreamingWorkspace({
  active,
  chat,
  onCancel,
  onRetry,
  onViewChange,
  project,
  projectId,
  state,
  terminal,
  view,
}: LiveStreamingWorkspaceProps) {
  return (
    <div className="animate-fade-in-up mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl">
      {project ? (
        <ProjectHeading
          actions={
            state.run ? (
              <RunHeaderActions
                active={active}
                mode="workspace"
                projectId={projectId}
                runId={state.run.id}
                terminal={terminal}
              />
            ) : null
          }
          badge={<RunStatusBadge status={state.status} />}
          project={project}
        />
      ) : null}

      <StreamingWorkspaceBody
        active={active}
        activeView={view}
        chat={chat}
        onCancel={onCancel}
        onRetry={onRetry}
        onViewChange={onViewChange}
        state={state}
      />
    </div>
  );
}

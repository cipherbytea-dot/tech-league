import type { ReactNode } from "react";

import type { WorkspaceViewMode } from "@/lib/workspace/model";

import { WorkspaceViewTabs } from "./WorkspaceViewTabs";

interface WorkspaceCardProps {
  activeView: WorkspaceViewMode;
  children: ReactNode;
  meta?: string | null;
  onViewChange: (view: WorkspaceViewMode) => void;
}

export function WorkspaceCard({
  activeView,
  children,
  meta,
  onViewChange,
}: WorkspaceCardProps) {
  return (
    <section className="card-surface workspace-card flex min-h-0 flex-col overflow-hidden">
      <header className="flex shrink-0 flex-col gap-2 border-b border-outline-variant bg-surface-container-low px-3 py-2.5 sm:flex-row sm:items-center sm:justify-between sm:px-5">
        <WorkspaceViewTabs activeView={activeView} onChange={onViewChange} />
        {meta ? (
          <span className="px-1 font-mono text-mono-sm text-on-surface-variant">
            {meta}
          </span>
        ) : null}
      </header>
      <div
        aria-labelledby={`workspace-view-tab-${activeView}`}
        className="flex min-h-0 flex-1 flex-col overflow-hidden"
        id="workspace-view-panel"
        role="tabpanel"
      >
        {children}
      </div>
    </section>
  );
}

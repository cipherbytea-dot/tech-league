"use client";

import { useRef } from "react";

import type { WorkspaceViewMode } from "@/lib/workspace/model";

interface WorkspaceViewTabsProps {
  activeView: WorkspaceViewMode;
  onChange: (view: WorkspaceViewMode) => void;
}

const TABS: { id: WorkspaceViewMode; label: string }[] = [
  { id: "percakapan", label: "Percakapan" },
  { id: "hasil", label: "Hasil" },
];

const BASE_CLASS =
  "flex-1 rounded-md px-4 py-1.5 text-label-md transition-colors duration-100 ease-out sm:flex-none";

function tabClass(active: boolean): string {
  return active
    ? `${BASE_CLASS} bg-primary text-on-primary`
    : `${BASE_CLASS} text-on-surface-variant hover:bg-surface-container-low hover:text-on-surface`;
}

export function WorkspaceViewTabs({
  activeView,
  onChange,
}: WorkspaceViewTabsProps) {
  const refs = useRef<Record<WorkspaceViewMode, HTMLButtonElement | null>>({
    percakapan: null,
    hasil: null,
  });

  function handleKeyDown(
    event: React.KeyboardEvent<HTMLButtonElement>,
    current: WorkspaceViewMode,
  ) {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") {
      return;
    }
    event.preventDefault();
    const next: WorkspaceViewMode =
      current === "percakapan" ? "hasil" : "percakapan";
    onChange(next);
    refs.current[next]?.focus();
  }

  return (
    <div
      aria-label="Tampilan Ruang Kerja"
      className="inline-flex w-full rounded-lg border border-outline-variant bg-surface-container-lowest p-1 sm:w-auto"
      role="tablist"
    >
      {TABS.map((tab) => {
        const active = tab.id === activeView;
        return (
          <button
            aria-controls="workspace-view-panel"
            aria-selected={active}
            className={tabClass(active)}
            id={`workspace-view-tab-${tab.id}`}
            key={tab.id}
            onClick={() => onChange(tab.id)}
            onKeyDown={(event) => handleKeyDown(event, tab.id)}
            ref={(node) => {
              refs.current[tab.id] = node;
            }}
            role="tab"
            tabIndex={active ? 0 : -1}
            type="button"
          >
            {tab.label}
          </button>
        );
      })}
    </div>
  );
}

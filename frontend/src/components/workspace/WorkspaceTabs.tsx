"use client";

import { useRef, type KeyboardEvent } from "react";

import type { WorkspaceTab } from "@/lib/workspace/model";
import {
  nextWorkspaceTab,
  workspacePanelId,
  workspaceTabId,
} from "@/lib/workspace/tabs";

interface WorkspaceTabsProps {
  activeTab: WorkspaceTab;
  findingCount: number;
  referenceCount: number;
  onChange: (tab: WorkspaceTab) => void;
}

const BASE_CLASS =
  "border-b-2 px-3 py-2 text-label-md transition-colors duration-100 ease-out";

function tabClass(active: boolean): string {
  return active
    ? `${BASE_CLASS} border-primary bg-surface-container-lowest text-primary`
    : `${BASE_CLASS} border-transparent bg-surface-container-low text-on-surface-variant hover:text-primary`;
}

const TABS: { id: WorkspaceTab; label: string }[] = [
  { id: "temuan", label: "Temuan" },
  { id: "pustaka", label: "Daftar Pustaka" },
];

export function WorkspaceTabs({
  activeTab,
  findingCount,
  referenceCount,
  onChange,
}: WorkspaceTabsProps) {
  const tabRefs = useRef<Record<WorkspaceTab, HTMLButtonElement | null>>({
    pustaka: null,
    temuan: null,
  });
  const counts: Record<WorkspaceTab, number> = {
    pustaka: referenceCount,
    temuan: findingCount,
  };

  function handleKeyDown(tab: WorkspaceTab, event: KeyboardEvent<HTMLButtonElement>) {
    const target = nextWorkspaceTab(tab, event.key);
    if (!target) {
      return;
    }
    event.preventDefault();
    onChange(target);
    tabRefs.current[target]?.focus();
  }

  return (
    <div
      aria-label="Tab Ruang Kerja"
      aria-orientation="horizontal"
      className="grid grid-cols-2 border-b border-outline-variant"
      role="tablist"
    >
      {TABS.map((tab) => {
        const active = tab.id === activeTab;
        return (
          <button
            aria-controls={workspacePanelId(tab.id)}
            aria-selected={active}
            className={tabClass(active)}
            id={workspaceTabId(tab.id)}
            key={tab.id}
            onClick={() => onChange(tab.id)}
            onKeyDown={(event) => handleKeyDown(tab.id, event)}
            ref={(node) => {
              tabRefs.current[tab.id] = node;
            }}
            role="tab"
            tabIndex={active ? 0 : -1}
            type="button"
          >
            {tab.label} ({counts[tab.id]})
          </button>
        );
      })}
    </div>
  );
}

"use client";

import { useState, type KeyboardEvent } from "react";

import { LandingWorkbenchPanel } from "@/components/landing/LandingWorkbenchPanel";
import {
  WORKBENCH_PANELS,
  type WorkbenchStatusKey,
} from "@/lib/landing/workbench";

const ACTIVE_TAB_CLASSES: Record<WorkbenchStatusKey, string> = {
  terverifikasi:
    "bg-landing-verified-bg font-semibold text-landing-verified",
  ditinjau: "bg-landing-review-bg font-semibold text-landing-review",
  bermasalah: "bg-landing-issue-bg font-semibold text-landing-issue",
};

const TAB_CLASS =
  "whitespace-nowrap rounded-[4px] px-3.5 py-[7px] text-sm text-landing-muted transition-colors hover:text-landing-ink max-[640px]:px-1 max-[640px]:py-2 max-[640px]:text-center max-[640px]:text-[13px]";

export function LandingWorkbench() {
  const [activeKey, setActiveKey] = useState<WorkbenchStatusKey>("terverifikasi");

  function handleTabKeyDown(
    event: KeyboardEvent<HTMLButtonElement>,
    key: WorkbenchStatusKey,
  ) {
    const currentIndex = WORKBENCH_PANELS.findIndex((item) => item.key === key);
    let nextIndex = currentIndex;
    if (event.key === "ArrowRight") {
      nextIndex = (currentIndex + 1) % WORKBENCH_PANELS.length;
    } else if (event.key === "ArrowLeft") {
      nextIndex =
        (currentIndex - 1 + WORKBENCH_PANELS.length) %
        WORKBENCH_PANELS.length;
    } else if (event.key === "Home") {
      nextIndex = 0;
    } else if (event.key === "End") {
      nextIndex = WORKBENCH_PANELS.length - 1;
    } else {
      return;
    }
    event.preventDefault();
    const nextPanel = WORKBENCH_PANELS[nextIndex];
    if (!nextPanel) {
      return;
    }
    setActiveKey(nextPanel.key);
    document.getElementById(`landing-wb-tab-${nextPanel.key}`)?.focus();
  }

  return (
    <div
      aria-label="Simulasi verifikasi pustaka"
      className="overflow-hidden rounded-[10px] border border-landing-line bg-white"
      role="region"
    >
      <div className="flex flex-col items-stretch gap-3 border-b border-landing-line bg-landing-surface px-4 py-3.5 md:flex-row md:flex-wrap md:items-center md:justify-between md:gap-5 md:px-5 md:py-4 lg:px-6 lg:py-[18px]">
        <div className="font-landing-display text-sm font-bold text-landing-ink">
          Simulasi verifikasi pustaka
        </div>
        <div
          aria-label="Filter status referensi"
          className="inline-flex gap-0.5 rounded-md border border-landing-line bg-white p-[3px] max-[640px]:grid max-[640px]:w-full max-[640px]:grid-cols-3"
          role="tablist"
        >
          {WORKBENCH_PANELS.map((panel) => {
            const active = panel.key === activeKey;
            return (
              <button
                aria-controls={`landing-wb-panel-${panel.key}`}
                aria-selected={active}
                className={`${TAB_CLASS} ${
                  active ? ACTIVE_TAB_CLASSES[panel.key] : "font-medium"
                }`}
                id={`landing-wb-tab-${panel.key}`}
                key={panel.key}
                onClick={() => setActiveKey(panel.key)}
                onKeyDown={(event) => handleTabKeyDown(event, panel.key)}
                role="tab"
                tabIndex={active ? 0 : -1}
                type="button"
              >
                {panel.tabLabel}
              </button>
            );
          })}
        </div>
      </div>

      {WORKBENCH_PANELS.map((panel) => (
        <LandingWorkbenchPanel
          active={panel.key === activeKey}
          key={panel.key}
          panel={panel}
        />
      ))}
    </div>
  );
}

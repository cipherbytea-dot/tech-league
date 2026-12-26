import type { WorkspaceTab } from "@/lib/workspace/model";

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
  const counts: Record<WorkspaceTab, number> = {
    pustaka: referenceCount,
    temuan: findingCount,
  };

  return (
    <div
      aria-label="Tab Ruang Kerja"
      className="grid grid-cols-2 border-b border-outline-variant"
      role="tablist"
    >
      {TABS.map((tab) => {
        const active = tab.id === activeTab;
        return (
          <button
            aria-selected={active}
            className={tabClass(active)}
            key={tab.id}
            onClick={() => onChange(tab.id)}
            role="tab"
            type="button"
          >
            <span className={active ? "animate-fade-in" : undefined}>
              {tab.label} ({counts[tab.id]})
            </span>
          </button>
        );
      })}
    </div>
  );
}

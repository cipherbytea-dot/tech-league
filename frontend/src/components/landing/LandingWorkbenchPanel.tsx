import { StatusBadge } from "@/components/tracking/StatusBadge";
import type { WorkbenchPanel } from "@/lib/landing/workbench";

const ROW_CLASS =
  "grid grid-cols-1 gap-2.5 border-b border-landing-line px-4 py-4 transition-colors duration-150 last:border-b-0 hover:bg-[#FAFBFD] md:grid-cols-[1.6fr_0.9fr] md:gap-x-5 md:gap-y-3 md:px-5 md:py-[18px] lg:grid-cols-[minmax(0,2.2fr)_minmax(0,0.9fr)_minmax(0,0.85fr)_minmax(0,1.3fr)] lg:gap-5 lg:px-6 lg:py-5";

const HEAD_CELLS = ["Entri pustaka", "Status", "Sumber", "Catatan kecocokan"];

interface LandingWorkbenchPanelProps {
  panel: WorkbenchPanel;
  active: boolean;
}

export function LandingWorkbenchPanel({
  panel,
  active,
}: LandingWorkbenchPanelProps) {
  return (
    <div
      aria-labelledby={`landing-wb-tab-${panel.key}`}
      hidden={!active}
      id={`landing-wb-panel-${panel.key}`}
      role="tabpanel"
      tabIndex={0}
    >
      <div className="flex flex-col items-start gap-1 border-b border-landing-line px-4 py-3 text-sm text-landing-muted md:flex-row md:items-center md:justify-between md:gap-4 md:px-6 md:py-3.5">
        <span>{panel.summary}</span>
        <span className="shrink-0 tabular-nums">
          {panel.entries.length} contoh entri
        </span>
      </div>
      <div>
        <div className="hidden border-b border-landing-line bg-white px-6 py-3 text-sm font-semibold text-landing-muted lg:grid lg:grid-cols-[minmax(0,2.2fr)_minmax(0,0.9fr)_minmax(0,0.85fr)_minmax(0,1.3fr)] lg:gap-5">
          {HEAD_CELLS.map((cell) => (
            <div key={cell}>{cell}</div>
          ))}
        </div>
        {panel.entries.map((entry) => (
          <div className={ROW_CLASS} key={entry.title}>
            <div>
              <div className="mb-1 text-sm font-semibold leading-[1.45] text-landing-ink">
                {entry.title}
              </div>
              <div className="text-sm leading-[1.45] text-landing-muted tabular-nums">
                {entry.meta}
              </div>
            </div>
            <div>
              <StatusBadge tone={entry.tone} variant="landing">
                {entry.statusLabel}
              </StatusBadge>
            </div>
            <div>
              <div className="text-sm font-medium text-landing-ink">
                {entry.source}
              </div>
              <div className="mt-0.5 text-sm text-landing-muted tabular-nums">
                {entry.score}
              </div>
            </div>
            <div className="text-sm leading-[1.5] text-landing-muted">
              {entry.note}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

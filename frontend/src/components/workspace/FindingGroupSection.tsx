import type { FindingView } from "@/lib/workspace/model";
import {
  findingListBadge,
  findingListSubtitle,
} from "@/lib/workspace/findings";

import { TONE_TEXT } from "./tone";

interface FindingGroupSectionProps {
  title: string;
  hint: string;
  headerClass: string;
  items: FindingView[];
  total: number;
  selectedId: string | null;
  onSelect: (id: string) => void;
}

export function FindingGroupSection({
  title,
  hint,
  headerClass,
  items,
  total,
  selectedId,
  onSelect,
}: FindingGroupSectionProps) {
  if (items.length === 0) {
    return null;
  }
  return (
    <section>
      <div
        className={`flex items-center justify-between gap-2 border-y border-outline-variant px-3 py-2 ${headerClass}`}
      >
        <h3 className="text-label-sm">
          {title} ({total})
        </h3>
        <span className="font-mono text-mono-sm">{hint}</span>
      </div>
      <ul>
        {items.map((view) => {
          const selected = view.id === selectedId;
          const badge = findingListBadge(view);
          return (
            <li key={view.id}>
              <button
                aria-pressed={selected}
                className={`flex w-full items-start justify-between gap-3 border-b border-outline-variant px-3 py-3 text-left transition-colors duration-100 ease-out last:border-b-0 ${
                  selected
                    ? "bg-surface-container-low"
                    : "bg-surface-container-lowest hover:bg-surface-container-low"
                }`}
                onClick={() => onSelect(view.id)}
                type="button"
              >
                <span className="min-w-0">
                  <span className="block text-label-md text-on-surface">
                    {view.title}
                  </span>
                  <span className="mt-1 block break-words font-mono text-mono-sm text-on-surface-variant">
                    {findingListSubtitle(view)}
                  </span>
                </span>
                <span
                  className={`shrink-0 text-label-sm ${TONE_TEXT[badge.tone]}`}
                >
                  {badge.label}
                </span>
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

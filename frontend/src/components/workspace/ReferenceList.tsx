import { StatusBadge } from "@/components/tracking/StatusBadge";
import type { ReferenceView } from "@/lib/workspace/model";
import {
  referenceDisplayTitle,
  referenceListBadge,
} from "@/lib/workspace/references";

interface ReferenceListProps {
  views: ReferenceView[];
  footer: string;
  selectedId: string | null;
  onSelect: (id: string) => void;
}

export function ReferenceList({
  views,
  footer,
  selectedId,
  onSelect,
}: ReferenceListProps) {
  return (
    <div>
      <ul>
        {views.map((view) => {
          const selected = view.reference.id === selectedId;
          const badge = referenceListBadge(view.reference);
          return (
            <li key={view.reference.id}>
              <button
                aria-pressed={selected}
                className={`flex w-full items-start justify-between gap-3 border-b border-outline-variant px-3 py-3 text-left transition-colors duration-100 ease-out ${
                  selected
                    ? "bg-surface-container-low"
                    : "bg-surface-container-lowest hover:bg-surface-container-low"
                }`}
                onClick={() => onSelect(view.reference.id)}
                type="button"
              >
                <span className="min-w-0">
                  <span className="block text-label-sm text-on-surface">
                    #{view.number} {referenceDisplayTitle(view.reference)}
                  </span>
                  <span className="mt-1 block break-words font-mono text-mono-sm text-on-surface-variant">
                    {view.listSubtitle}
                  </span>
                </span>
                <StatusBadge
                  className="shrink-0 px-2 py-0.5 text-label-sm"
                  tone={badge.tone}
                >
                  {badge.label}
                </StatusBadge>
              </button>
            </li>
          );
        })}
      </ul>
      {footer ? (
        <p className="border-t border-outline-variant bg-surface-container-low px-3 py-3 text-center text-body-sm text-on-surface-variant">
          {footer}
        </p>
      ) : null}
    </div>
  );
}

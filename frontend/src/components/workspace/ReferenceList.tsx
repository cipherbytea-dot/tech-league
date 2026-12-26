import { Pagination } from "@/components/common/Pagination";
import { StatusBadge } from "@/components/tracking/StatusBadge";
import type { ReferenceView } from "@/lib/workspace/model";
import {
  referenceDisplayTitle,
  referenceListBadge,
} from "@/lib/workspace/references";
import { usePagination } from "@/lib/usePagination";

interface ReferenceListProps {
  views: ReferenceView[];
  selectedId: string | null;
  onSelect: (id: string) => void;
}

export function ReferenceList({
  views,
  selectedId,
  onSelect,
}: ReferenceListProps) {
  const viewsKey = views.map((view) => view.reference.id).join("|");
  const pager = usePagination(views, viewsKey);

  return (
    <div>
      <ul>
        {pager.items.map((view) => {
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
      <div className="px-3 pb-3">
        <Pagination
          end={pager.end}
          label="Paginasi daftar pustaka"
          onPageChange={pager.setPage}
          page={pager.page}
          pageCount={pager.pageCount}
          start={pager.start}
          total={pager.total}
        />
      </div>
    </div>
  );
}

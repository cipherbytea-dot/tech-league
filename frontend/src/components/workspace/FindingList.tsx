import { useMemo } from "react";

import { Pagination } from "@/components/common/Pagination";
import { groupFindings } from "@/lib/workspace/findings";
import type { FindingGroups } from "@/lib/workspace/model";
import { usePagination } from "@/lib/usePagination";

import { FindingGroupSection } from "./FindingGroupSection";

interface FindingListProps {
  groups: FindingGroups;
  selectedId: string | null;
  onSelect: (id: string) => void;
}

export function FindingList({
  groups,
  selectedId,
  onSelect,
}: FindingListProps) {
  const items = useMemo(
    () => [...groups.penggugur, ...groups.catatan],
    [groups],
  );
  const itemsKey = items.map((item) => item.id).join("|");
  const pager = usePagination(items, itemsKey);
  const pageGroups = useMemo(() => groupFindings(pager.items), [pager.items]);

  return (
    <div>
      <FindingGroupSection
        headerClass="bg-error-container text-on-error-container"
        hint="Berpotensi menggugurkan"
        items={pageGroups.penggugur}
        onSelect={onSelect}
        selectedId={selectedId}
        title="Wajib Diperbaiki"
        total={groups.penggugur.length}
      />
      <FindingGroupSection
        headerClass="bg-warning-container text-on-warning-container"
        hint="Bisa dirapikan otomatis"
        items={pageGroups.catatan}
        onSelect={onSelect}
        selectedId={selectedId}
        title="Saran Perbaikan"
        total={groups.catatan.length}
      />
      <div className="px-3 pb-3">
        <Pagination
          end={pager.end}
          label="Paginasi daftar temuan"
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

import { Pagination } from "@/components/common/Pagination";
import { ProjectRow } from "@/components/home/ProjectRow";
import type { ProjectListItem } from "@/lib/api/types";
import { usePagination } from "@/lib/usePagination";

interface ProjectTableProps {
  projects: ProjectListItem[];
  onDelete: (project: ProjectListItem) => void;
  resetKey?: string;
}

const HEAD_CLASSES =
  "whitespace-nowrap border-b border-outline-variant bg-surface-container-low px-4 py-[9px] text-left text-label-sm text-on-surface-variant";

export function ProjectTable({
  projects,
  onDelete,
  resetKey = "",
}: ProjectTableProps) {
  const pager = usePagination(projects, resetKey);

  return (
    <div>
      <div className="overflow-x-auto rounded-md border border-outline-variant bg-surface-container-lowest">
        <table className="w-full min-w-[930px] table-fixed border-collapse lg:min-w-[1000px]">
          <colgroup>
            <col className="w-[360px] lg:w-[40%]" />
            <col className="w-[200px] lg:w-[24%]" />
            <col className="w-[210px] lg:w-[19%]" />
            <col className="w-[200px] lg:w-[18%]" />
          </colgroup>
          <thead>
            <tr>
              <th className={HEAD_CLASSES}>Proposal</th>
              <th className={`${HEAD_CLASSES} pl-2 lg:pl-4`}>Hasil Pemeriksaan</th>
              <th className={HEAD_CLASSES}>Daftar Pustaka</th>
              <th className={`${HEAD_CLASSES} text-right`}>Aksi</th>
            </tr>
          </thead>
          <tbody>
            {projects.length === 0 ? (
              <tr>
                <td
                  className="px-4 py-10 text-center text-body-md text-on-surface-variant"
                  colSpan={4}
                >
                  Tidak ada proyek pada filter ini.
                </td>
              </tr>
            ) : (
              pager.items.map((project) => (
                <ProjectRow key={project.id} onDelete={onDelete} project={project} />
              ))
            )}
          </tbody>
        </table>
      </div>
      <Pagination
        end={pager.end}
        label="Paginasi daftar proyek"
        onPageChange={pager.setPage}
        page={pager.page}
        pageCount={pager.pageCount}
        start={pager.start}
        total={pager.total}
      />
    </div>
  );
}

import { ProjectRow } from "@/components/home/ProjectRow";
import type { ProjectListItem } from "@/lib/api/types";

interface ProjectTableProps {
  projects: ProjectListItem[];
}

const HEAD_CLASSES =
  "whitespace-nowrap border-b border-outline-variant bg-surface-container-low px-4 py-[9px] text-left text-label-sm text-on-surface-variant";

export function ProjectTable({ projects }: ProjectTableProps) {
  return (
    <div className="overflow-x-auto rounded-md border border-outline-variant bg-surface-container-lowest">
      <table className="w-full min-w-[930px] table-fixed border-collapse lg:min-w-[1000px]">
        <colgroup>
          <col className="w-[330px] lg:w-[40%]" />
          <col className="w-[172px] lg:w-[20.8%]" />
          <col className="w-[200px] lg:w-[15.85%]" />
          <col className="w-[100px] lg:w-[10%]" />
          <col className="w-[128px] lg:w-[13.3%]" />
        </colgroup>
        <thead>
          <tr>
            <th className={HEAD_CLASSES}>Proposal</th>
            <th className={`${HEAD_CLASSES} pl-2 lg:pl-4`}>Hasil Pemeriksaan</th>
            <th className={HEAD_CLASSES}>Daftar Pustaka</th>
            <th className={HEAD_CLASSES}>Batas Waktu</th>
            <th className={`${HEAD_CLASSES} text-right`}>Aksi</th>
          </tr>
        </thead>
        <tbody>
          {projects.length === 0 ? (
            <tr>
              <td
                className="px-4 py-10 text-center text-body-md text-on-surface-variant"
                colSpan={5}
              >
                Tidak ada proyek pada filter ini.
              </td>
            </tr>
          ) : (
            projects.map((project) => (
              <ProjectRow key={project.id} project={project} />
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}

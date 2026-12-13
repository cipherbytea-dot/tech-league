import { ProjectRow } from "@/components/home/ProjectRow";
import type { ProjectListItem } from "@/lib/api/types";

interface ProjectTableProps {
  projects: ProjectListItem[];
}

const HEAD_CLASSES =
  "whitespace-nowrap border-b border-outline-variant bg-surface-container-low px-4 py-3 text-left text-label-md text-on-surface-variant";

export function ProjectTable({ projects }: ProjectTableProps) {
  return (
    <div className="overflow-x-auto rounded-md border border-outline-variant bg-surface-container-lowest">
      <table className="w-full min-w-[880px] border-collapse">
        <thead>
          <tr>
            <th className={HEAD_CLASSES}>Proposal</th>
            <th className={HEAD_CLASSES}>Hasil Pemeriksaan</th>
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

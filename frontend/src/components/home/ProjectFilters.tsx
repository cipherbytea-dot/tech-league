import { IconSearch } from "@/components/icons";
import type { ProjectListItem } from "@/lib/api/types";
import {
  PROJECT_TABS,
  type ProjectFilter,
} from "@/lib/home/summary";

interface ProjectFiltersProps {
  filter: ProjectFilter;
  onFilterChange: (filter: ProjectFilter) => void;
  onQueryChange: (query: string) => void;
  projects: ProjectListItem[];
  query: string;
}

export function ProjectFilters({
  filter,
  onFilterChange,
  onQueryChange,
  projects,
  query,
}: ProjectFiltersProps) {
  return (
    <div className="flex flex-col gap-gutter-md xl:flex-row xl:items-center xl:justify-between">
      <div
        aria-label="Filter status proyek"
        className="flex flex-wrap gap-1"
        role="group"
      >
        {PROJECT_TABS.map((tab) => {
          const count = projects.filter(
            (project) => !tab.status || project.status === tab.status,
          ).length;
          const active = filter === tab.id;
          return (
            <button
              aria-pressed={active}
              className={[
                "rounded border px-4 py-1 text-[11.25px] font-bold leading-4 transition-colors duration-100 ease-out",
                active
                  ? "border-primary bg-primary text-on-primary"
                  : "border-outline-variant bg-surface-container-lowest text-on-surface hover:bg-surface-container-low",
              ].join(" ")}
              key={tab.id}
              onClick={() => onFilterChange(tab.id)}
              type="button"
            >
              {tab.label} ({count})
            </button>
          );
        })}
      </div>

      <label className="relative block w-full xl:w-[255px]">
        <span className="sr-only">Cari judul atau skema</span>
        <IconSearch className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-on-surface-variant" />
        <input
          className="w-full rounded border border-outline-variant bg-surface-container-lowest py-1 pl-9 pr-3 text-body-md outline-none transition-colors duration-100 ease-out placeholder:text-on-surface-variant focus:border-primary"
          onChange={(event) => onQueryChange(event.target.value)}
          placeholder="Cari judul atau skema..."
          type="search"
          value={query}
        />
      </label>
    </div>
  );
}

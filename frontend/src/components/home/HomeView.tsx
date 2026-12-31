"use client";

import { useMemo, useState } from "react";

import { ConfirmDeleteDialog } from "@/components/history/ConfirmDeleteDialog";
import { HomeEmptyState } from "@/components/home/HomeEmptyState";
import { HomeHeader } from "@/components/home/HomeHeader";
import { HomeLoadError } from "@/components/home/HomeLoadError";
import { HomeSummaryCards } from "@/components/home/HomeSummaryCards";
import { ProjectFilters } from "@/components/home/ProjectFilters";
import { ProjectTable } from "@/components/home/ProjectTable";
import {
  filterProjects,
  summarizeProjects,
  type ProjectFilter,
} from "@/lib/home/summary";
import { useDemoEmpty } from "@/lib/home/useDemoEmpty";
import { useHomeDelete } from "@/lib/home/useHomeDelete";
import { useHomeProjects } from "@/lib/home/useHomeProjects";

interface HomeViewProps {
  demo: boolean;
  deletedNotice?: boolean;
}

export function HomeView({ demo, deletedNotice = false }: HomeViewProps) {
  const { projects, loading, error, reload } = useHomeProjects(demo);
  const emptyDemo = useDemoEmpty();
  const [filter, setFilter] = useState<ProjectFilter>("all");
  const [query, setQuery] = useState("");
  const deletion = useHomeDelete(demo, deletedNotice, reload);

  const source = useMemo(
    () => (demo && emptyDemo ? [] : projects),
    [demo, emptyDemo, projects],
  );
  const summary = useMemo(() => summarizeProjects(source), [source]);
  const visible = useMemo(
    () => filterProjects(source, filter, query),
    [filter, source, query],
  );

  return (
    <div className="animate-fade-in-up mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl">
      <HomeHeader />
      {deletion.notice ? (
        <p
          className="mt-gutter-lg rounded-md border border-success bg-success-container px-4 py-3 text-body-sm text-on-success-container"
          role="status"
        >
          {deletion.notice}
        </p>
      ) : null}
      {deletion.actionError ? (
        <p
          className="mt-gutter-lg rounded-md border border-error bg-error-container px-4 py-3 text-body-sm text-on-error-container"
          role="alert"
        >
          {deletion.actionError}
        </p>
      ) : null}
      <div className="mt-gutter-xl">
        {loading ? (
          <div className="space-y-3" role="status">
            <p className="text-body-md text-on-surface-variant">
              Memuat daftar proyek...
            </p>
            <div aria-hidden="true" className="space-y-2">
              <div className="skeleton h-3 w-2/3" />
              <div className="skeleton h-3 w-full" />
              <div className="skeleton h-3 w-5/6" />
            </div>
          </div>
        ) : error ? (
          <HomeLoadError message={error} onRetry={reload} />
        ) : source.length === 0 ? (
          <HomeEmptyState />
        ) : (
          <>
            <HomeSummaryCards summary={summary} />
            <div className="mt-8">
              <ProjectFilters
                filter={filter}
                onFilterChange={setFilter}
                onQueryChange={setQuery}
                projects={source}
                query={query}
              />
            </div>
            <div className="mt-4">
              <ProjectTable
                projects={visible}
                onDelete={deletion.requestDelete}
                resetKey={`${filter}|${query}`}
              />
            </div>
          </>
        )}
      </div>
      <ConfirmDeleteDialog
        onClose={deletion.close}
        onConfirm={() => {
          void deletion.confirm();
        }}
        open={deletion.selected !== null}
        pending={deletion.pending}
      />
    </div>
  );
}

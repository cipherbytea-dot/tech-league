"use client";

import { useEffect, useMemo, useState } from "react";

import { HomeEmptyState } from "@/components/home/HomeEmptyState";
import { HomeHeader } from "@/components/home/HomeHeader";
import { HomeLoadError } from "@/components/home/HomeLoadError";
import { HomeSummaryCards } from "@/components/home/HomeSummaryCards";
import { ProjectFilters } from "@/components/home/ProjectFilters";
import { ProjectTable } from "@/components/home/ProjectTable";
import { ApiError } from "@/lib/api/client";
import { listProjects } from "@/lib/api/projects";
import type { ProjectListItem } from "@/lib/api/types";
import { isTokenValid } from "@/lib/auth/token";
import { DEMO_PROJECTS } from "@/lib/home/demo";
import {
  filterProjects,
  summarizeProjects,
  type ProjectFilter,
} from "@/lib/home/summary";
import { useDemoEmpty } from "@/lib/home/useDemoEmpty";

const PROJECT_LIMIT = 100;

interface HomeViewProps {
  demo: boolean;
}

export function HomeView({ demo }: HomeViewProps) {
  const [projects, setProjects] = useState<ProjectListItem[]>(
    demo ? DEMO_PROJECTS : [],
  );
  const emptyDemo = useDemoEmpty();
  const [loading, setLoading] = useState(!demo);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<ProjectFilter>("all");
  const [query, setQuery] = useState("");
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      try {
        const response = await listProjects({ limit: PROJECT_LIMIT });
        if (!cancelled) {
          setProjects(response.items);
          setError(null);
        }
      } catch (cause) {
        if (!cancelled) {
          setError(
            cause instanceof ApiError
              ? cause.message
              : "Daftar proyek gagal dimuat. Periksa koneksi lalu coba lagi.",
          );
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    // Sesi sungguhan selalu memakai data API, bahkan saat
    // NEXT_PUBLIC_TRACKING_DEMO=1. Data demo hanya ditampilkan bila belum ada
    // sesi yang valid (mis. pengunjung demo atau akun baru yang baru daftar).
    if (isTokenValid()) {
      void load();
      return () => {
        cancelled = true;
      };
    }

    if (demo) {
      return;
    }

    void load();
    return () => {
      cancelled = true;
    };
  }, [demo, reloadKey]);

  function retry() {
    setLoading(true);
    setReloadKey((key) => key + 1);
  }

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
    <div className="mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl">
      <HomeHeader />

      <div className="mt-gutter-xl">
        {loading ? (
          <p className="text-body-md text-on-surface-variant">
            Memuat daftar proyek...
          </p>
        ) : error ? (
          <HomeLoadError message={error} onRetry={retry} />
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
              <ProjectTable projects={visible} />
            </div>
          </>
        )}
      </div>
    </div>
  );
}

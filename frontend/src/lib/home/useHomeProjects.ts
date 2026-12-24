"use client";

import { useEffect, useState } from "react";

import { ApiError } from "@/lib/api/client";
import { listProjects } from "@/lib/api/projects";
import type { ProjectListItem } from "@/lib/api/types";
import { isTokenValid } from "@/lib/auth/token";
import { DEMO_PROJECTS } from "@/lib/home/demo";

const PROJECT_LIMIT = 100;

export interface HomeProjectsController {
  projects: ProjectListItem[];
  loading: boolean;
  error: string | null;
  reload: () => void;
}

export function useHomeProjects(demo: boolean): HomeProjectsController {
  const [projects, setProjects] = useState<ProjectListItem[]>(
    demo ? DEMO_PROJECTS : [],
  );
  const [loading, setLoading] = useState(!demo);
  const [error, setError] = useState<string | null>(null);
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

  return {
    projects,
    loading,
    error,
    reload: () => setReloadKey((key) => key + 1),
  };
}

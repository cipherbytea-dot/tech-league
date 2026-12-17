"use client";

import { useEffect, useState } from "react";

import { ApiError } from "@/lib/api/client";
import { getCurrentUser } from "@/lib/api/auth";
import { getProject } from "@/lib/api/projects";
import { getRevisionDiff, listProjectRevisions } from "@/lib/api/revisions";
import type { Role } from "@/lib/api/types";

import { demoCompareData } from "./demo";
import type { CompareData } from "./model";

export interface CompareDataController {
  data: CompareData | null;
  loading: boolean;
  error: string | null;
}

export function useCompareData(
  projectId: string,
  revisionId: string | null,
  demo: boolean,
  demoRole: Role,
): CompareDataController {
  const [data, setData] = useState<CompareData | null>(() =>
    demo ? demoCompareData(demoRole) : null,
  );
  const [loading, setLoading] = useState(!demo);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (demo) {
      return;
    }
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const [project, revisions, user] = await Promise.all([
          getProject(projectId),
          listProjectRevisions(projectId, 100),
          getCurrentUser(),
        ]);
        const revision =
          revisions.items.find((item) => item.id === revisionId) ??
          revisions.items[0] ??
          null;
        if (!revision) {
          throw new Error("Belum ada revisi untuk dibandingkan.");
        }
        const diff = await getRevisionDiff(revision.id);
        if (!cancelled) {
          setData({ diff, project, role: user.role });
        }
      } catch (cause) {
        if (!cancelled) {
          setError(
            cause instanceof ApiError
              ? cause.message
              : "Perbandingan versi gagal dimuat. Periksa koneksi lalu coba lagi.",
          );
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [demo, projectId, revisionId]);

  return { data, error, loading };
}

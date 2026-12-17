"use client";

import { useCallback, useEffect, useState } from "react";

import { getCurrentUser } from "@/lib/api/auth";
import { ApiError } from "@/lib/api/client";
import {
  getProjectMonitoring,
  listProjectArtifacts,
  listProjectAudit,
  listProjectRuns,
} from "@/lib/api/history";
import { getProject } from "@/lib/api/projects";
import { listReferences } from "@/lib/api/references";
import type { Role } from "@/lib/api/types";

import { demoHistoryData } from "./demo";
import type { HistoryData } from "./model";

export interface HistoryDataController {
  data: HistoryData | null;
  loading: boolean;
  error: string | null;
  reload: () => void;
}

export function useHistoryData(
  projectId: string,
  demo: boolean,
  demoRole: Role,
): HistoryDataController {
  const [data, setData] = useState<HistoryData | null>(() =>
    demo ? demoHistoryData(demoRole) : null,
  );
  const [loading, setLoading] = useState(!demo);
  const [error, setError] = useState<string | null>(null);
  const [reloadToken, setReloadToken] = useState(0);

  useEffect(() => {
    if (demo) {
      return;
    }
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const [project, runs, audit, artifacts, monitoring, references, user] =
          await Promise.all([
            getProject(projectId),
            listProjectRuns(projectId),
            listProjectAudit(projectId),
            listProjectArtifacts(projectId),
            getProjectMonitoring(projectId),
            listReferences(projectId, { limit: 100 }),
            getCurrentUser(),
          ]);
        if (!cancelled) {
          setData({
            artifacts: artifacts.items,
            audit: audit.items,
            monitoring,
            project,
            references: references.items,
            role: user.role,
            runs: runs.items,
          });
        }
      } catch (cause) {
        if (!cancelled) {
          setError(
            cause instanceof ApiError
              ? cause.message
              : "Riwayat proyek gagal dimuat. Periksa koneksi lalu coba lagi.",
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
  }, [demo, projectId, reloadToken]);

  const reload = useCallback(() => {
    setReloadToken((value) => value + 1);
  }, []);

  return { data, error, loading, reload };
}

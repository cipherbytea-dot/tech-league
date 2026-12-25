"use client";

import { useCallback, useState } from "react";

import { ApiError } from "@/lib/api/client";
import {
  acknowledgeMonitoringAlert,
  deleteProject,
  downloadArtifactFile,
  runMonitoringNow,
} from "@/lib/api/history";
import { downloadRevisionFile } from "@/lib/api/revisions";

import { saveBlob } from "./download";

export interface HistoryActionsController {
  pending: string | null;
  error: string | null;
  notice: string | null;
  clearError: () => void;
  clearNotice: () => void;
  downloadPdf: (artifactId: string) => Promise<void>;
  downloadRevision: (revisionId: string, filename: string) => Promise<void>;
  removeProject: (projectId: string) => Promise<"deleted" | "simulated">;
  runMonitoring: (projectId: string) => Promise<void>;
  acknowledgeAlert: (alertId: string) => Promise<void>;
}

const DEMO_NOTICES = {
  acknowledge: "Mode demo: pengakuan peringatan disimulasikan tanpa menyimpan data.",
  delete: "Mode demo: penghapusan proyek disimulasikan tanpa menyimpan data.",
  monitoring: "Mode demo: pemeriksaan ulang disimulasikan tanpa memanggil server.",
  pdf: "Mode demo: lampiran audit tidak diunduh dari server.",
  revision: "Mode demo: berkas revisi tidak diunduh dari server.",
} as const;

function errorMessage(cause: unknown, fallback: string): string {
  return cause instanceof ApiError ? cause.message : fallback;
}

export function useHistoryActions(demo = false): HistoryActionsController {
  const [pending, setPending] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const clearError = useCallback(() => setError(null), []);
  const clearNotice = useCallback(() => setNotice(null), []);

  const downloadPdf = useCallback(
    async (artifactId: string) => {
      if (demo) {
        setError(null);
        setNotice(DEMO_NOTICES.pdf);
        return;
      }
      setPending("pdf");
      setError(null);
      try {
        const file = await downloadArtifactFile(
          artifactId,
          "Lampiran_Riwayat_Audit.pdf",
        );
        saveBlob(file.blob, file.filename);
      } catch (cause) {
        setError(errorMessage(cause, "Lampiran audit gagal diunduh."));
      } finally {
        setPending(null);
      }
    },
    [demo],
  );

  const downloadRevision = useCallback(
    async (revisionId: string, filename: string) => {
      if (demo) {
        setError(null);
        setNotice(DEMO_NOTICES.revision);
        return;
      }
      setPending("revision");
      setError(null);
      try {
        const file = await downloadRevisionFile(revisionId, filename);
        saveBlob(file.blob, file.filename);
      } catch (cause) {
        setError(errorMessage(cause, "Berkas revisi gagal diunduh."));
      } finally {
        setPending(null);
      }
    },
    [demo],
  );

  const removeProject = useCallback(
    async (projectId: string) => {
      if (demo) {
        setError(null);
        setNotice(DEMO_NOTICES.delete);
        return "simulated";
      }
      setPending("delete");
      setError(null);
      try {
        await deleteProject(projectId);
        return "deleted";
      } catch (cause) {
        setError(errorMessage(cause, "Data proyek gagal dihapus."));
        throw cause;
      } finally {
        setPending(null);
      }
    },
    [demo],
  );

  const runMonitoring = useCallback(
    async (projectId: string) => {
      if (demo) {
        setError(null);
        setNotice(DEMO_NOTICES.monitoring);
        return;
      }
      setPending("monitoring");
      setError(null);
      try {
        await runMonitoringNow(projectId);
      } catch (cause) {
        setError(errorMessage(cause, "Pemantauan ulang gagal dijalankan."));
      } finally {
        setPending(null);
      }
    },
    [demo],
  );

  const acknowledgeAlert = useCallback(
    async (alertId: string) => {
      if (demo) {
        setError(null);
        setNotice(DEMO_NOTICES.acknowledge);
        return;
      }
      setPending(`alert:${alertId}`);
      setError(null);
      try {
        await acknowledgeMonitoringAlert(alertId);
      } catch (cause) {
        setError(errorMessage(cause, "Peringatan belum dapat diakui."));
      } finally {
        setPending(null);
      }
    },
    [demo],
  );

  return {
    acknowledgeAlert,
    clearError,
    clearNotice,
    downloadPdf,
    downloadRevision,
    error,
    notice,
    pending,
    removeProject,
    runMonitoring,
  };
}

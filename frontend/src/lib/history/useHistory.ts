"use client";

import { useEffect, useState } from "react";

import { getCurrentUser } from "@/lib/api/auth";
import {
  acknowledgeMonitoringAlert,
  downloadArtifactBlob,
  downloadDocumentBlob,
  getProjectMonitoring,
  getRevisionDiff,
  listProjectArtifacts,
  listProjectAudit,
  listProjectRevisions,
  runProjectMonitoring,
} from "@/lib/api/history";
import { deleteProject } from "@/lib/api/projects";
import { listReferences } from "@/lib/api/references";
import { getProject, listProjectRuns } from "@/lib/api/runs";
import type { RevisionDiff } from "@/lib/api/types";
import type { StatusTone } from "@/lib/tracking/labels";

import {
  DEMO_HISTORY_NOW,
  demoHistoryData,
} from "./demo";
import {
  deleteSuccessNotice,
  canConfirmDelete,
} from "./delete";
import {
  buildDemoFinalText,
  demoFinalFilename,
  downloadText,
  triggerBlobDownload,
} from "./download";
import {
  deleteProjectErrorMessage,
  historyErrorMessage,
  isEndpointUnavailable,
} from "./errors";
import { formatWibDateTime } from "./format";
import { buildLiveHistoryData } from "./live";
import type { HistoryData, HistoryScenario } from "./model";
import { buildMonitoringView, runNowSuccessNotice, withMonitoring } from "./monitoring";

export interface HistoryNotice {
  message: string;
  tone: StatusTone;
}

interface UseHistoryOptions {
  mode: "demo" | "live";
  projectId: string;
  scenario: HistoryScenario;
  initialDeleteOpen: boolean;
}

export interface HistoryController {
  data: HistoryData | null;
  loading: boolean;
  loadError: string | null;
  retry: () => void;
  notice: HistoryNotice | null;
  clearNotice: () => void;
  deleteOpen: boolean;
  openDelete: () => void;
  closeDelete: () => void;
  deleting: boolean;
  downloadingFinal: boolean;
  runningMonitoring: boolean;
  acknowledging: boolean;
  runMonitoringNow: () => Promise<void>;
  acknowledgeAlert: (alertId: string) => Promise<void>;
  confirmDelete: (confirmed: boolean) => Promise<boolean>;
  downloadFinal: () => Promise<void>;
}

async function loadDiffs(revisions: { id: string }[]): Promise<Record<string, RevisionDiff>> {
  const diffs: Record<string, RevisionDiff> = {};
  const settled = await Promise.allSettled(
    revisions.map(async (revision) => ({
      diff: await getRevisionDiff(revision.id),
      id: revision.id,
    })),
  );
  for (const result of settled) {
    if (result.status === "fulfilled") {
      diffs[result.value.id] = result.value.diff;
    }
  }
  return diffs;
}

export function useHistory({
  mode,
  projectId,
  scenario,
  initialDeleteOpen,
}: UseHistoryOptions): HistoryController {
  const isDemo = mode === "demo";
  const [data, setData] = useState<HistoryData | null>(() =>
    isDemo ? demoHistoryData(scenario) : null,
  );
  const [loading, setLoading] = useState(!isDemo);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [reloadToken, setReloadToken] = useState(0);
  const [notice, setNotice] = useState<HistoryNotice | null>(null);
  const [deleteOpen, setDeleteOpen] = useState(initialDeleteOpen);
  const [deleting, setDeleting] = useState(false);
  const [downloadingFinal, setDownloadingFinal] = useState(false);
  const [runningMonitoring, setRunningMonitoring] = useState(false);
  const [acknowledging, setAcknowledging] = useState(false);

  useEffect(() => {
    if (isDemo) {
      return;
    }
    let cancelled = false;
    async function load() {
      setLoading(true);
      setLoadError(null);
      try {
        const [project, runs, user, references] = await Promise.all([
          getProject(projectId),
          listProjectRuns(projectId, { limit: 100 }),
          getCurrentUser(),
          listReferences(projectId, { limit: 100 }),
        ]);
        const monitoring = await getProjectMonitoring(projectId).catch((error) => {
          if (isEndpointUnavailable(error)) {
            return null;
          }
          throw error;
        });
        const optional = async <T,>(
          request: Promise<T>,
        ): Promise<T | null> =>
          request.catch((error: unknown) => {
            if (isEndpointUnavailable(error)) {
              return null;
            }
            throw error;
          });
        const audit = await optional(listProjectAudit(projectId, { limit: 100 }));
        const revisions = await optional(
          listProjectRevisions(projectId, { limit: 100 }),
        );
        const artifacts = await optional(
          listProjectArtifacts(projectId, { limit: 100 }),
        );
        const diffs = revisions ? await loadDiffs(revisions.items) : {};
        if (cancelled) {
          return;
        }
        setData(
          buildLiveHistoryData({
            artifacts: artifacts?.items ?? null,
            audit: audit?.items ?? null,
            auditUnavailable: audit === null,
            diffs,
            monitoring,
            monitoringUnavailable: monitoring === null,
            now: new Date().toISOString(),
            project,
            references: references.items,
            revisions: revisions?.items ?? null,
            runs: runs.items,
            user,
          }),
        );
      } catch (error) {
        if (!cancelled) {
          setLoadError(historyErrorMessage(error, "Data riwayat tidak dapat dimuat."));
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
  }, [isDemo, projectId, reloadToken]);

  function clearNotice() {
    setNotice(null);
  }

  function retry() {
    setReloadToken((value) => value + 1);
  }

  function openDelete() {
    setDeleteOpen(true);
  }

  function closeDelete() {
    setDeleteOpen(false);
  }

  async function refreshMonitoring() {
    if (!data) {
      return;
    }
    if (isDemo) {
      const nextView = {
        ...data.monitoring,
        alerts: data.monitoring.alerts.map((alert) =>
          alert.acknowledged
            ? alert
            : {
                ...alert,
                acknowledged: true,
                acknowledgedLabel: formatWibDateTime(DEMO_HISTORY_NOW),
              },
        ),
        canAcknowledge: false,
        lastCheckedAt: DEMO_HISTORY_NOW,
        lastCheckedLabel: formatWibDateTime(DEMO_HISTORY_NOW),
      };
      setData(withMonitoring(data, nextView));
      return;
    }
    const [project, monitoring, references] = await Promise.all([
      getProject(projectId),
      getProjectMonitoring(projectId),
      listReferences(projectId, { limit: 100 }),
    ]);
    const view = buildMonitoringView({
      canRunNow: data.canManage,
      references: references.items,
      response: monitoring,
      submitted: project.status === "submitted",
      unavailable: false,
    });
    setData((current) => (current ? withMonitoring(current, view) : current));
  }

  async function runMonitoringNow() {
    if (!data || runningMonitoring) {
      return;
    }
    setRunningMonitoring(true);
    try {
      if (isDemo) {
        const checked = data.monitoring.totalJobs;
        await refreshMonitoring();
        setNotice({
          message: `Mode demo — ${runNowSuccessNotice({
            alerts_created: 0,
            checked,
            project_id: projectId,
            status: "submitted",
          })}`,
          tone: "success",
        });
        return;
      }
      const result = await runProjectMonitoring(projectId);
      await refreshMonitoring();
      setNotice({ message: runNowSuccessNotice(result), tone: "success" });
    } catch (error) {
      setNotice({
        message: historyErrorMessage(error, "Pemeriksaan ulang pustaka gagal dijalankan."),
        tone: "error",
      });
    } finally {
      setRunningMonitoring(false);
    }
  }

  async function acknowledgeAlert(alertId: string) {
    if (!data || acknowledging) {
      return;
    }
    setAcknowledging(true);
    try {
      if (isDemo) {
        await refreshMonitoring();
        setNotice({
          message: "Peringatan pemantauan diakui di mode demo. Tidak ada data nyata yang berubah.",
          tone: "success",
        });
        return;
      }
      await acknowledgeMonitoringAlert(alertId);
      await refreshMonitoring();
      setNotice({ message: "Peringatan pemantauan telah diakui.", tone: "success" });
    } catch (error) {
      setNotice({
        message: historyErrorMessage(error, "Peringatan gagal diakui."),
        tone: "error",
      });
    } finally {
      setAcknowledging(false);
    }
  }

  async function confirmDelete(confirmed: boolean): Promise<boolean> {
    if (!data || deleting) {
      return false;
    }
    if (!data.canManage) {
      setNotice({
        message: "Penghapusan proyek hanya dapat dilakukan oleh pemilik proyek.",
        tone: "error",
      });
      return false;
    }
    if (!canConfirmDelete(confirmed)) {
      setNotice({
        message: "Centang pernyataan konfirmasi sebelum menghapus proyek.",
        tone: "error",
      });
      return false;
    }
    setDeleting(true);
    try {
      if (!isDemo) {
        await deleteProject(projectId);
      }
      setData((current) =>
        current
          ? {
              ...current,
              deleted: true,
              finalArtifactId: null,
              finalDocumentId: null,
            }
          : current,
      );
      setDeleteOpen(false);
      setNotice({
        message: deleteSuccessNotice(isDemo ? "demo" : "live"),
        tone: "success",
      });
      return true;
    } catch (error) {
      setNotice({
        message: deleteProjectErrorMessage(error),
        tone: "error",
      });
      return false;
    } finally {
      setDeleting(false);
    }
  }

  async function downloadFinal() {
    if (!data || downloadingFinal) {
      return;
    }
    setDownloadingFinal(true);
    try {
      if (isDemo) {
        const filename = demoFinalFilename(data.latestVersion);
        downloadText(buildDemoFinalText(data), filename);
        setNotice({
          message:
            "Berkas final sintetis mode demo diunduh sebagai teks. Naskah asli tidak pernah ditimpa.",
          tone: "success",
        });
        return;
      }
      if (data.finalDocumentId) {
        const blob = await downloadDocumentBlob(data.finalDocumentId);
        triggerBlobDownload(
          blob,
          data.finalFilename ?? `Proposal_${data.latestVersion}.docx`,
        );
        return;
      }
      if (data.finalArtifactId) {
        const blob = await downloadArtifactBlob(data.finalArtifactId);
        triggerBlobDownload(blob, data.finalFilename ?? "Paket_Final.zip");
        return;
      }
      setNotice({
        message: "Berkas final belum tersedia di server untuk proyek ini.",
        tone: "warning",
      });
    } catch (error) {
      setNotice({
        message: historyErrorMessage(error, "Berkas final gagal diunduh."),
        tone: "error",
      });
    } finally {
      setDownloadingFinal(false);
    }
  }

  return {
    acknowledgeAlert,
    acknowledging,
    clearNotice,
    closeDelete,
    confirmDelete,
    data,
    deleteOpen,
    deleting,
    downloadingFinal,
    downloadFinal,
    loadError,
    loading,
    notice,
    openDelete,
    retry,
    runMonitoringNow,
    runningMonitoring,
  };
}

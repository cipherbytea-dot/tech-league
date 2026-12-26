"use client";

import { useEffect, useState } from "react";

import { getCurrentUser } from "@/lib/api/auth";
import {
  getRunApprovals,
  submitFinalApproval as submitFinalApprovalRequest,
} from "@/lib/api/approvals";
import { uploadDocument } from "@/lib/api/documents";
import { listProjectAudit } from "@/lib/api/history";
import { getReferenceSummary } from "@/lib/api/references";
import { getProject, getRun } from "@/lib/api/runs";
import type { Finding } from "@/lib/api/types";

import {
  DEMO_DECIDED_AT,
  DEMO_ENDORSEMENT_UPLOADED_AT,
  DEMO_FINAL_PACKAGE,
  DEMO_OUTPUT_FILES,
  demoApprovalData,
} from "./demo";
import { approvalErrorMessage } from "./errors";
import { loadRunFindingDetails } from "./findingDetails";
import { formatWibDateTime } from "./format";
import { newIdempotencyKey } from "./ids";
import { buildLiveApprovalData } from "./live";
import {
  automaticDecisionFromAudit,
  buildFinalApprovalDecisions,
  bulkAcceptDecisions,
  canApproveAllLegacy,
  canSubmitFinalApproval,
  canUploadEndorsement,
  finalApprovalResponseNotice,
  isDecisionsEditable,
  toggleDecisionAccepted,
  type ApprovalActionResult,
  type ApprovalData,
  type ApprovalDecisionKind,
  type ApprovalNotice,
  type ApprovalScenario,
} from "./model";
import { normalizeRevisionAction } from "./revision";
import {
  withEndorsement,
  withFinalApprovalSubmitted,
  withFindingDecision,
} from "./transitions";
import { NOTE_MAX_CHARS, validateEndorsementUpload } from "./validation";

interface UseApprovalGateOptions {
  mode: "demo" | "live";
  projectId: string;
  runId?: string | null;
  scenario: ApprovalScenario;
}

export interface ApprovalController {
  data: ApprovalData | null;
  loading: boolean;
  loadError: string | null;
  retry: () => void;
  notice: ApprovalNotice | null;
  clearNotice: () => void;
  confirmed: boolean;
  setConfirmed: (confirmed: boolean) => void;
  submitting: boolean;
  uploading: boolean;
  busy: boolean;
  toggleAccepted: (findingId: string) => void;
  saveFindingDecision: (
    findingId: string,
    decision: ApprovalDecisionKind,
    note: string,
    editedAction: unknown,
  ) => ApprovalActionResult;
  submitFinalApproval: () => Promise<boolean>;
  approveAll: () => Promise<boolean>;
  uploadEndorsement: (file: File, note: string) => Promise<ApprovalActionResult>;
}

async function loadDecidedContext(
  projectId: string,
  runId: string,
  status: string,
  findings: Finding[] | null,
): Promise<{ runFindings: Finding[] | null; automaticDecision: boolean }> {
  const auditPage = await listProjectAudit(projectId, 100).catch(() => null);
  const automaticDecision =
    auditPage !== null
      ? automaticDecisionFromAudit(auditPage.items, runId)
      : status === "completed" && findings !== null && findings.length === 0;
  return { automaticDecision, runFindings: findings };
}

export function useApprovalGate({
  mode,
  projectId,
  runId,
  scenario,
}: UseApprovalGateOptions): ApprovalController {
  const isDemo = mode === "demo";
  const [data, setData] = useState<ApprovalData | null>(() =>
    isDemo ? demoApprovalData(scenario) : null,
  );
  const [runIdState, setRunIdState] = useState<string | null>(runId ?? null);
  const [loading, setLoading] = useState(!isDemo);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [reloadToken, setReloadToken] = useState(0);
  const [notice, setNotice] = useState<ApprovalNotice | null>(null);
  const [confirmed, setConfirmed] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [uploading, setUploading] = useState(false);

  useEffect(() => {
    if (isDemo) {
      return;
    }
    let cancelled = false;
    async function load() {
      setLoading(true);
      setLoadError(null);
      try {
        const project = await getProject(projectId);
        if (cancelled) {
          return;
        }
        const targetRunId = runId ?? project.latest_run_id;
        if (!targetRunId) {
          setLoadError("Belum ada pemeriksaan untuk proyek ini.");
          return;
        }
        const [run, approvals, user, referenceSummary, findingDetails] =
          await Promise.all([
            getRun(targetRunId),
            getRunApprovals(targetRunId),
            getCurrentUser(),
            getReferenceSummary(projectId).catch(() => null),
            loadRunFindingDetails(targetRunId).catch(() => null),
          ]);
        const decidedContext =
          run.status === "awaiting_approval"
            ? { automaticDecision: false, runFindings: null }
            : await loadDecidedContext(
                projectId,
                targetRunId,
                run.status,
                findingDetails,
              );
        if (cancelled) {
          return;
        }
        setRunIdState(targetRunId);
        setData(
          buildLiveApprovalData({
            approvals,
            findingDetails,
            project,
            referenceSummary,
            run,
            user,
            ...decidedContext,
          }),
        );
      } catch (error) {
        if (!cancelled) {
          setLoadError(
            approvalErrorMessage(error, "Data persetujuan tidak dapat dimuat."),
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
  }, [isDemo, projectId, reloadToken, runId]);

  function clearNotice() {
    setNotice(null);
  }

  function retry() {
    setReloadToken((value) => value + 1);
  }

  function toggleAccepted(findingId: string) {
    setData((current) => {
      if (!current || !isDecisionsEditable(current)) {
        return current;
      }
      const previous = current.decisions[findingId];
      if (!previous) {
        return current;
      }
      return withFindingDecision(
        current,
        findingId,
        toggleDecisionAccepted(previous),
      );
    });
  }

  function saveFindingDecision(
    findingId: string,
    decision: ApprovalDecisionKind,
    note: string,
    editedAction: unknown,
  ): ApprovalActionResult {
    if (!data) {
      return { error: "Data persetujuan belum dimuat.", ok: false };
    }
    if (!isDecisionsEditable(data)) {
      return {
        error:
          "Keputusan hanya dapat diubah selama Persetujuan Final masih menunggu.",
        ok: false,
      };
    }
    if (!data.findings.some((finding) => finding.id === findingId)) {
      return { error: "Temuan tidak ditemukan pada daftar ini.", ok: false };
    }
    if (note.trim().length > NOTE_MAX_CHARS) {
      return {
        error: `Catatan maksimum ${NOTE_MAX_CHARS} karakter.`,
        ok: false,
      };
    }
    if (decision === "edit") {
      const action = normalizeRevisionAction(editedAction);
      if (!action) {
        return {
          error:
            "Suntingan tidak memenuhi aksi revisi yang diizinkan. Periksa nilai dan batasnya.",
          ok: false,
        };
      }
      setData((current) =>
        current
          ? withFindingDecision(current, findingId, {
              decision,
              editedAction: action,
              note: note.trim(),
            })
          : current,
      );
      return { ok: true };
    }
    setData((current) =>
      current
        ? withFindingDecision(current, findingId, {
            decision,
            editedAction: null,
            note: note.trim(),
          })
        : current,
    );
    return { ok: true };
  }

  async function submitFinalApproval(): Promise<boolean> {
    if (!data || submitting) {
      return false;
    }
    const built = buildFinalApprovalDecisions(data.findings, data.decisions);
    if (!built.ok) {
      setNotice({ message: built.error, tone: "error" });
      return false;
    }
    if (!canSubmitFinalApproval(data, confirmed)) {
      setNotice({
        message:
          data.pendingApproval
            ? "Centang pernyataan konfirmasi sebelum menyimpan Persetujuan Final."
            : "Persetujuan Final tidak sedang menunggu keputusan.",
        tone: "error",
      });
      return false;
    }
    if (!isDemo) {
      if (!runIdState) {
        setNotice({
          message: "Pemeriksaan belum dimuat. Muat ulang halaman.",
          tone: "error",
        });
        return false;
      }
      setSubmitting(true);
      try {
        const response = await submitFinalApprovalRequest(
          runIdState,
          built.decisions,
          newIdempotencyKey("final-approval"),
        );
        setConfirmed(false);
        setNotice(finalApprovalResponseNotice(response));
        if (response.status === "awaiting_approval") {
          return false;
        }
        if (!response.replayed) {
          setData((current) =>
            current
              ? withFinalApprovalSubmitted(
                  current,
                  response.status,
                  formatWibDateTime(new Date().toISOString()),
                )
              : current,
          );
        }
        retry();
        return true;
      } catch (error) {
        setNotice({
          message: approvalErrorMessage(
            error,
            "Persetujuan Final gagal disimpan.",
          ),
          tone: "error",
        });
        return false;
      } finally {
        setSubmitting(false);
      }
    }
    setData((current) =>
      current
        ? {
            ...withFinalApprovalSubmitted(
              current,
              "completed",
              formatWibDateTime(DEMO_DECIDED_AT),
            ),
            finalPackage: DEMO_FINAL_PACKAGE,
            outputFiles: DEMO_OUTPUT_FILES,
          }
        : current,
    );
    setConfirmed(false);
    setNotice({
      message:
        "Persetujuan Final tersimpan di mode demo. Belum ada data yang dikirim ke server.",
      tone: "success",
    });
    return true;
  }

  async function approveAll(): Promise<boolean> {
    if (!data || submitting) {
      return false;
    }
    if (!canApproveAllLegacy(data)) {
      setNotice({
        message:
          "Tombol Setujui Semua hanya untuk pemeriksaan warisan yang menunggu Persetujuan Final.",
        tone: "error",
      });
      return false;
    }
    const decisions = bulkAcceptDecisions(data.findings);
    if (isDemo) {
      setData((current) =>
        current
          ? {
              ...withFinalApprovalSubmitted(
                current,
                "completed",
                formatWibDateTime(DEMO_DECIDED_AT),
              ),
              finalPackage: DEMO_FINAL_PACKAGE,
              outputFiles: DEMO_OUTPUT_FILES,
            }
          : current,
      );
      setNotice({
        message:
          "Semua temuan disetujui di mode demo. Belum ada data yang dikirim ke server.",
        tone: "success",
      });
      return true;
    }
    if (!runIdState) {
      setNotice({
        message: "Pemeriksaan belum dimuat. Muat ulang halaman.",
        tone: "error",
      });
      return false;
    }
    setSubmitting(true);
    try {
      const response = await submitFinalApprovalRequest(
        runIdState,
        decisions,
        newIdempotencyKey("final-approval-bulk"),
      );
      setConfirmed(false);
      setNotice(finalApprovalResponseNotice(response));
      if (response.status === "awaiting_approval") {
        return false;
      }
      if (!response.replayed) {
        setData((current) =>
          current
            ? withFinalApprovalSubmitted(
                current,
                response.status,
                formatWibDateTime(new Date().toISOString()),
              )
            : current,
        );
      }
      retry();
      return true;
    } catch (error) {
      setNotice({
        message: approvalErrorMessage(
          error,
          "Persetujuan Final gagal disimpan.",
        ),
        tone: "error",
      });
      return false;
    } finally {
      setSubmitting(false);
    }
  }

  async function uploadEndorsement(
    file: File,
    note: string,
  ): Promise<ApprovalActionResult> {
    if (!data || uploading) {
      return { error: "Data persetujuan belum siap.", ok: false };
    }
    if (!canUploadEndorsement(data)) {
      return {
        error:
          "Halaman pengesahan hanya dapat diunggah selama Persetujuan Final masih menunggu.",
        ok: false,
      };
    }
    const validation = validateEndorsementUpload(
      { name: file.name, size: file.size },
      note,
    );
    if (!validation.ok) {
      return { error: validation.error, ok: false };
    }
    setUploading(true);
    try {
      if (isDemo) {
        setData((current) =>
          current
            ? withEndorsement(current, {
                createdAt: DEMO_ENDORSEMENT_UPLOADED_AT,
                filename: file.name,
                note: validation.normalizedNote,
                sizeBytes: file.size,
                uploaded: true,
                versionLabel: current.nextVersion,
              })
            : current,
        );
        setNotice({
          message:
            "Halaman pengesahan dilampirkan di mode demo. Berkas asli tidak ditimpa dan belum ada yang dikirim.",
          tone: "success",
        });
        return { ok: true };
      }
      const uploaded = await uploadDocument(projectId, {
        file,
        idempotencyKey: newIdempotencyKey("endorsement"),
        kind: "endorsement",
        note: validation.normalizedNote,
      });
      setData((current) =>
        current
          ? {
              ...current,
              endorsement: {
                createdAt: uploaded.created_at,
                filename: uploaded.original_filename,
                note: validation.normalizedNote,
                sizeBytes: uploaded.size_bytes,
                uploaded: true,
                versionLabel: uploaded.version_label ?? current.nextVersion,
              },
            }
          : current,
      );
      setNotice({
        message:
          "Halaman pengesahan tersimpan. Berkas asli tidak ditimpa dan revisi menjadi berkas terpisah.",
        tone: "success",
      });
      return { ok: true };
    } catch (error) {
      return {
        error: approvalErrorMessage(
          error,
          "Halaman pengesahan gagal diunggah.",
        ),
        ok: false,
      };
    } finally {
      setUploading(false);
    }
  }

  return {
    approveAll,
    busy: submitting || uploading,
    clearNotice,
    confirmed,
    data,
    loadError,
    loading,
    notice,
    retry,
    saveFindingDecision,
    setConfirmed,
    submitFinalApproval,
    submitting,
    toggleAccepted,
    uploadEndorsement,
    uploading,
  };
}

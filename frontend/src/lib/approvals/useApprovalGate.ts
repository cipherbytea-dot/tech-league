"use client";

import { useEffect, useState } from "react";

import { getCurrentUser } from "@/lib/api/auth";
import {
  getRunApprovals,
  submitGate1 as submitGate1Request,
  submitGate2 as submitGate2Request,
} from "@/lib/api/approvals";
import { uploadDocument } from "@/lib/api/documents";
import { getReferenceSummary } from "@/lib/api/references";
import { getProject, getRun } from "@/lib/api/runs";
import type { Gate2Request } from "@/lib/api/types";

import {
  DEMO_ENDORSEMENT_UPLOADED_AT,
  DEMO_FINAL_PACKAGE,
  DEMO_GATE1_SUBMITTED_AT,
  DEMO_GATE2_AUTHORIZED_AT,
  DEMO_OUTPUT_FILES,
  demoApprovalData,
} from "./demo";
import { approvalErrorMessage } from "./errors";
import { formatWibDateTime } from "./format";
import { newIdempotencyKey } from "./ids";
import { buildLiveApprovalData } from "./live";
import {
  buildGate1Decisions,
  buildGate2Request,
  canOpenGate2Decision,
  canSubmitGate1,
  canUploadEndorsement,
  gate1SuccessMessage,
  isGate1Editable,
  toggleDecisionAccepted,
  type ApprovalDecisionKind,
  type ApprovalGateData,
  type ApprovalNotice,
  type ApprovalRole,
  type ApprovalScenario,
  type GateActionResult,
} from "./model";
import { normalizeRevisionAction } from "./revision";
import {
  withEndorsement,
  withFindingDecision,
  withGate1Submitted,
  withGate2Authorized,
  withGate2Rejected,
} from "./transitions";
import { NOTE_MAX_CHARS, validateEndorsementUpload } from "./validation";

interface UseApprovalGateOptions {
  mode: "demo" | "live";
  projectId: string;
  runId?: string | null;
  role: ApprovalRole;
  scenario: ApprovalScenario;
}

export interface ApprovalGateController {
  data: ApprovalGateData | null;
  loading: boolean;
  loadError: string | null;
  retry: () => void;
  notice: ApprovalNotice | null;
  clearNotice: () => void;
  gate1Confirmed: boolean;
  setGate1Confirmed: (confirmed: boolean) => void;
  gate2Confirmed: boolean;
  setGate2Confirmed: (confirmed: boolean) => void;
  gate1Submitting: boolean;
  uploading: boolean;
  gate2Submitting: boolean;
  busy: boolean;
  toggleAccepted: (findingId: string) => void;
  saveFindingDecision: (
    findingId: string,
    decision: ApprovalDecisionKind,
    note: string,
    editedAction: unknown,
  ) => GateActionResult;
  submitGate1: () => Promise<boolean>;
  uploadEndorsement: (file: File, note: string) => Promise<GateActionResult>;
  submitGate2: (
    decision: Gate2Request["decision"],
    note: string,
  ) => Promise<GateActionResult>;
}

export function useApprovalGate({
  mode,
  projectId,
  runId,
  role,
  scenario,
}: UseApprovalGateOptions): ApprovalGateController {
  const isDemo = mode === "demo";
  const [data, setData] = useState<ApprovalGateData | null>(() =>
    isDemo ? demoApprovalData(scenario, role) : null,
  );
  const [runIdState, setRunIdState] = useState<string | null>(runId ?? null);
  const [loading, setLoading] = useState(!isDemo);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [reloadToken, setReloadToken] = useState(0);
  const [notice, setNotice] = useState<ApprovalNotice | null>(null);
  const [gate1Confirmed, setGate1Confirmed] = useState(false);
  const [gate2Confirmed, setGate2Confirmed] = useState(false);
  const [gate1Submitting, setGate1Submitting] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [gate2Submitting, setGate2Submitting] = useState(false);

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
        const [run, approvals, user, referenceSummary] = await Promise.all([
          getRun(targetRunId),
          getRunApprovals(targetRunId),
          getCurrentUser(),
          getReferenceSummary(projectId).catch(() => null),
        ]);
        if (cancelled) {
          return;
        }
        setRunIdState(targetRunId);
        setData(
          buildLiveApprovalData({
            approvals,
            project,
            referenceSummary,
            run,
            user,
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
      if (!current || !isGate1Editable(current)) {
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
  ): GateActionResult {
    if (!data) {
      return { error: "Data persetujuan belum dimuat.", ok: false };
    }
    if (!isGate1Editable(data)) {
      return {
        error:
          "Keputusan hanya dapat diubah oleh Pengusul sebelum Gerbang 1 disimpan.",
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

  async function submitGate1(): Promise<boolean> {
    if (!data || gate1Submitting) {
      return false;
    }
    if (data.role !== "pengusul") {
      setNotice({
        message: "Hanya Pengusul yang dapat menyimpan persetujuan tahap 1.",
        tone: "error",
      });
      return false;
    }
    const built = buildGate1Decisions(data.findings, data.decisions);
    if (!built.ok) {
      setNotice({ message: built.error, tone: "error" });
      return false;
    }
    if (!canSubmitGate1(data, gate1Confirmed)) {
      setNotice({
        message:
          "Centang pernyataan konfirmasi Pengusul sebelum menyimpan persetujuan.",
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
      setGate1Submitting(true);
      try {
        const response = await submitGate1Request(
          runIdState,
          built.decisions,
          newIdempotencyKey("gate1"),
        );
        setData((current) =>
          current
            ? withGate1Submitted(
                current,
                formatWibDateTime(new Date().toISOString()),
              )
            : current,
        );
        setGate1Confirmed(false);
        setNotice({
          message: gate1SuccessMessage(response.status),
          tone: "success",
        });
        return true;
      } catch (error) {
        setNotice({
          message: approvalErrorMessage(
            error,
            "Keputusan Gerbang 1 gagal disimpan.",
          ),
          tone: "error",
        });
        return false;
      } finally {
        setGate1Submitting(false);
      }
    }
    setData((current) =>
      current
        ? withGate1Submitted(
            current,
            formatWibDateTime(DEMO_GATE1_SUBMITTED_AT),
          )
        : current,
    );
    setGate1Confirmed(false);
    setNotice({
      message:
        "Persetujuan Pengusul tersimpan di mode demo. Belum ada data yang dikirim ke server.",
      tone: "success",
    });
    return true;
  }

  async function uploadEndorsement(
    file: File,
    note: string,
  ): Promise<GateActionResult> {
    if (!data || uploading) {
      return { error: "Data persetujuan belum siap.", ok: false };
    }
    if (!canUploadEndorsement(data)) {
      return {
        error:
          "Halaman pengesahan hanya dapat diunggah Pengusul sebelum Gerbang 2 diputus.",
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

  async function submitGate2(
    decision: Gate2Request["decision"],
    note: string,
  ): Promise<GateActionResult> {
    if (!data || gate2Submitting) {
      return { error: "Data persetujuan belum siap.", ok: false };
    }
    const built = buildGate2Request(data, gate2Confirmed, decision, note);
    if (!built.ok) {
      return { error: built.error, ok: false };
    }
    if (!canOpenGate2Decision(data)) {
      return {
        error: "Gerbang 2 tidak sedang menunggu otorisasi peninjau.",
        ok: false,
      };
    }
    if (!isDemo) {
      if (!runIdState) {
        return { error: "Pemeriksaan belum dimuat.", ok: false };
      }
      setGate2Submitting(true);
      try {
        const response = await submitGate2Request(
          runIdState,
          built.input,
          newIdempotencyKey("gate2"),
        );
        if (decision === "authorize") {
          setData((current) =>
            current
              ? withGate2Authorized(current, {
                  label: formatWibDateTime(new Date().toISOString()),
                })
              : current,
          );
          setGate2Confirmed(false);
          if (response.status === "failed") {
            setNotice({
              message:
                "Otorisasi tercatat, tetapi pengiriman paket gagal. Periksa Riwayat untuk mengulang pengiriman.",
              tone: "error",
            });
          } else {
            setNotice({
              message:
                response.status === "completed"
                  ? "Otorisasi tercatat dan paket telah dikirim."
                  : "Otorisasi tercatat; pengiriman paket sedang berjalan.",
              tone: "success",
            });
          }
          return { ok: true };
        }
        setData((current) =>
          current ? withGate2Rejected(current) : current,
        );
        setGate2Confirmed(false);
        setNotice({
          message:
            "Peninjau menolak pengiriman. Berkas tidak dikirim dan alasan tercatat di audit.",
          tone: "neutral",
        });
        return { ok: true };
      } catch (error) {
        return {
          error: approvalErrorMessage(
            error,
            "Keputusan Gerbang 2 gagal disimpan.",
          ),
          ok: false,
        };
      } finally {
        setGate2Submitting(false);
      }
    }
    if (decision === "authorize") {
      setData((current) =>
        current
          ? withGate2Authorized(current, {
              finalPackage: DEMO_FINAL_PACKAGE,
              label: formatWibDateTime(DEMO_GATE2_AUTHORIZED_AT),
              outputFiles: DEMO_OUTPUT_FILES,
            })
          : current,
      );
      setGate2Confirmed(false);
      setNotice({
        message:
          "Otorisasi tercatat di mode demo. Berkas final ditandai siap tanpa pengiriman nyata.",
        tone: "success",
      });
      return { ok: true };
    }
    setData((current) => (current ? withGate2Rejected(current) : current));
    setGate2Confirmed(false);
    setNotice({
      message:
        "Penolakan tercatat di mode demo. Berkas tidak dikirim dan tidak ada data nyata yang berubah.",
      tone: "neutral",
    });
    return { ok: true };
  }

  return {
    busy: gate1Submitting || uploading || gate2Submitting,
    clearNotice,
    data,
    gate1Confirmed,
    gate1Submitting,
    gate2Confirmed,
    gate2Submitting,
    loadError,
    loading,
    notice,
    retry,
    saveFindingDecision,
    setGate1Confirmed,
    setGate2Confirmed,
    submitGate1,
    submitGate2,
    toggleAccepted,
    uploadEndorsement,
    uploading,
  };
}

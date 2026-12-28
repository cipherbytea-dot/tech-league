"use client";

import { useCallback, useEffect, useState } from "react";

import {
  downloadRevisionFile,
  getRevisionDiff,
  listProjectRevisions,
} from "@/lib/api/revisions";
import type { RevisionDiff } from "@/lib/api/types";

import { approvalErrorMessage } from "./errors";

interface UseRevisionDiffOptions {
  enabled: boolean;
  projectId: string;
  runId: string | null;
  refreshToken: string;
}

export interface RevisionDiffController {
  diff: RevisionDiff | null;
  revisionId: string | null;
  loading: boolean;
  error: string | null;
  downloading: boolean;
  downloadError: string | null;
  retry: () => void;
  download: () => Promise<void>;
}

export function useRevisionDiff({
  enabled,
  projectId,
  runId,
  refreshToken,
}: UseRevisionDiffOptions): RevisionDiffController {
  const [revisionId, setRevisionId] = useState<string | null>(null);
  const [diff, setDiff] = useState<RevisionDiff | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [reloadToken, setReloadToken] = useState(0);
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState<string | null>(null);

  useEffect(() => {
    if (!enabled) {
      return;
    }
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError(null);
      setDownloadError(null);
      setRevisionId(null);
      setDiff(null);
      try {
        if (!runId) {
          return;
        }
        const revisions = await listProjectRevisions(projectId);
        if (cancelled) {
          return;
        }
        const match =
          revisions.items.find((item) => item.run_id === runId) ?? null;
        if (!match) {
          return;
        }
        const detail = await getRevisionDiff(match.id);
        if (cancelled) {
          return;
        }
        setRevisionId(match.id);
        setDiff(detail);
      } catch (loadError) {
        if (!cancelled) {
          setError(
            approvalErrorMessage(
              loadError,
              "Perubahan berkas revisi tidak dapat dimuat.",
            ),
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
  }, [enabled, projectId, reloadToken, refreshToken, runId]);

  const retry = useCallback(() => {
    setReloadToken((value) => value + 1);
  }, []);

  async function download() {
    if (!revisionId || downloading) {
      return;
    }
    setDownloading(true);
    setDownloadError(null);
    try {
      const file = await downloadRevisionFile(
        revisionId,
        diff?.output.filename ?? "revisi.docx",
      );
      const url = URL.createObjectURL(file.blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = file.filename;
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (downloadFailure) {
      setDownloadError(
        approvalErrorMessage(downloadFailure, "Berkas revisi gagal diunduh."),
      );
    } finally {
      setDownloading(false);
    }
  }

  return {
    diff,
    download,
    downloadError,
    downloading,
    error,
    loading,
    retry,
    revisionId,
  };
}

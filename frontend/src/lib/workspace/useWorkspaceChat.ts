"use client";

import { useCallback, useEffect, useMemo, useState } from "react";

import { ApiError } from "@/lib/api/client";
import { listChatMessages, sendChatMessage } from "@/lib/api/chat";
import { startRun } from "@/lib/api/runs";
import type {
  ChatMessage,
  ProjectDetail,
  Run,
  ToolMeta,
} from "@/lib/api/types";
import type { TraceEntry } from "@/lib/tracking/reducer";

import { buildChatTimeline, canStartRunFor } from "./chat";
import type { ChatController, ChatTimelineEntry } from "./chat";
import type { WorkspaceAgentStep } from "./model";

const DEFAULT_GOAL = "Periksa proposal sesuai panduan.";
const MESSAGE_LIMIT = 100;

interface UseWorkspaceChatOptions {
  projectId: string;
  project: ProjectDetail | null;
  run: Run | null;
  active: boolean;
  trace: TraceEntry[];
  steps: WorkspaceAgentStep[];
  tools: ToolMeta[];
  onRunStarted: (runId: string) => void;
}

function chatError(error: unknown, fallback: string): string {
  if (error instanceof ApiError) {
    return error.message;
  }
  if (error instanceof TypeError) {
    return "Tidak dapat menghubungi server. Periksa koneksi lalu coba lagi.";
  }
  return fallback;
}

function mergeMessages(
  current: ChatMessage[],
  incoming: ChatMessage[],
): ChatMessage[] {
  const seen = new Set(current.map((message) => message.id));
  const next = [...current];
  for (const message of incoming) {
    if (!seen.has(message.id)) {
      seen.add(message.id);
      next.push(message);
    }
  }
  return next;
}

export function useWorkspaceChat({
  projectId,
  project,
  run,
  active,
  trace,
  steps,
  tools,
  onRunStarted,
}: UseWorkspaceChatOptions): ChatController {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [starting, setStarting] = useState(false);
  const [goal, setGoal] = useState("");

  useEffect(() => {
    let cancelled = false;
    listChatMessages(projectId)
      .then((page) => {
        if (!cancelled) {
          setMessages(page.items.slice(-MESSAGE_LIMIT));
          setError(null);
        }
      })
      .catch((cause: unknown) => {
        if (!cancelled) {
          setError(chatError(cause, "Percakapan tidak dapat dimuat."));
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [projectId]);

  const submit = useCallback(() => {
    const text = draft.trim();
    if (!text || sending || starting || active) {
      return;
    }
    setSending(true);
    setError(null);
    sendChatMessage(projectId, text)
      .then((response) => {
        setMessages((current) =>
          mergeMessages(current, [
            response.user_message,
            response.assistant_message,
          ]),
        );
        setDraft("");
        setGoal(response.goal);
        if (response.run_id) {
          onRunStarted(response.run_id);
        }
      })
      .catch((cause: unknown) => {
        setError(chatError(cause, "Pesan tidak dapat dikirim."));
      })
      .finally(() => setSending(false));
  }, [active, draft, onRunStarted, projectId, sending, starting]);

  const start = useCallback(() => {
    if (starting || sending || active || !project) {
      return;
    }
    setStarting(true);
    setError(null);
    const cleanGoal = (
      draft.trim() ||
      goal ||
      project.goal ||
      DEFAULT_GOAL
    ).slice(0, 1000);
    startRun(projectId, {
      draft_document_id: null,
      goal: cleanGoal,
      guide_document_id: null,
      ruleset_id: null,
    })
      .then((response) => {
        setDraft("");
        setGoal(cleanGoal);
        onRunStarted(response.run_id);
      })
      .catch((cause: unknown) => {
        setError(chatError(cause, "Pemeriksaan belum dapat dimulai."));
      })
      .finally(() => setStarting(false));
  }, [active, draft, goal, onRunStarted, project, projectId, sending, starting]);

  const entries: ChatTimelineEntry[] = useMemo(
    () =>
      buildChatTimeline({
        messages,
        runStartedAt: run?.started_at ?? null,
        steps,
        tools,
        trace,
      }),
    [messages, run?.started_at, steps, tools, trace],
  );

  const canStartRun = canStartRunFor({
    active,
    hasProject: Boolean(project),
    projectStatus: project?.status,
    sending,
    starting,
  });

  return {
    canSend: !sending && !starting && !active && draft.trim().length > 0,
    canStartRun,
    draft,
    entries,
    error,
    inputDisabled: active || loading || sending || starting,
    loading,
    readOnlyNote: active
      ? "Agen sedang bekerja. Kirim pesan baru setelah pemeriksaan selesai."
      : loading
        ? "Memuat percakapan..."
        : null,
    sending,
    setDraft,
    startRun: start,
    startLabel: run ? "Mulai Pemeriksaan Ulang" : "Mulai Pemeriksaan",
    starting,
    submit,
  };
}

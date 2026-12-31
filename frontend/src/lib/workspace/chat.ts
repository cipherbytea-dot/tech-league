import type {
  ChatMessage,
  PlanStepStatus,
  ToolMeta,
} from "@/lib/api/types";
import { toolLabel, toolTag } from "@/lib/tracking/labels";
import type { TraceEntry } from "@/lib/tracking/reducer";
import type { StatusTone } from "@/lib/tracking/labels";

import type { WorkspaceAgentStep } from "./model";

export type ChatEntryKind =
  | "message"
  | "plan"
  | "thought"
  | "tool"
  | "finding"
  | "status"
  | "error";

export interface ChatTimelineEntry {
  id: string;
  role: "user" | "assistant";
  kind: ChatEntryKind;
  label: string | null;
  body: string;
  tone: StatusTone;
  createdAt: string | null;
}

export interface BuildChatTimelineInput {
  messages: ChatMessage[];
  steps: WorkspaceAgentStep[];
  trace: TraceEntry[];
  tools: ToolMeta[];
  runStartedAt?: string | null;
}

export interface ChatController {
  entries: ChatTimelineEntry[];
  loading: boolean;
  error: string | null;
  sending: boolean;
  starting: boolean;
  draft: string;
  setDraft: (value: string) => void;
  submit: () => void;
  startRun: () => void;
  startLabel: string;
  canStartRun: boolean;
  canSend: boolean;
  inputDisabled: boolean;
  readOnlyNote: string | null;
}

const PLAN_TONES: Record<PlanStepStatus, StatusTone> = {
  pending: "neutral",
  running: "primary",
  done: "success",
  skipped: "neutral",
};

function entryOrder(left: ChatTimelineEntry, right: ChatTimelineEntry): number {
  if (left.createdAt === right.createdAt) {
    return 0;
  }
  if (left.createdAt === null) {
    return -1;
  }
  if (right.createdAt === null) {
    return 1;
  }
  return left.createdAt.localeCompare(right.createdAt);
}

function messageEntry(message: ChatMessage): ChatTimelineEntry {
  return {
    id: `message-${message.id}`,
    role: message.role,
    kind: "message",
    label: null,
    body: message.content,
    tone: "neutral",
    createdAt: message.created_at,
  };
}

function stepEntry(step: WorkspaceAgentStep): ChatTimelineEntry {
  return {
    id: `step-${step.step}`,
    role: "assistant",
    kind: "plan",
    label: `Langkah ${step.step}`,
    body: `${step.label} · ${step.note}`,
    tone: PLAN_TONES[step.status],
    createdAt: null,
  };
}

function traceTone(entry: TraceEntry): StatusTone {
  if (entry.kind === "error" || entry.status === "error") {
    return "error";
  }
  if (entry.kind === "finding") {
    return "error";
  }
  if (entry.kind === "thought") {
    return "primary";
  }
  if (entry.status === "ok") {
    return "success";
  }
  return "neutral";
}

function traceKind(entry: TraceEntry): ChatEntryKind {
  if (entry.kind === "thought") {
    return "thought";
  }
  if (entry.kind === "finding") {
    return "finding";
  }
  if (entry.kind === "error") {
    return "error";
  }
  if (entry.toolName) {
    return "tool";
  }
  return "status";
}

function traceLabel(entry: TraceEntry, tools: ToolMeta[]): string {
  if (entry.kind === "thought") {
    return "Penalaran";
  }
  if (entry.kind === "finding") {
    return "Temuan";
  }
  if (entry.kind === "error") {
    return "Galat";
  }
  if (entry.kind === "gate") {
    return "Peninjauan Hasil";
  }
  if (entry.toolName) {
    return `${toolTag(entry.toolName)} · ${toolLabel(entry.toolName, tools)}`;
  }
  return "Status";
}

function traceBody(entry: TraceEntry, tools: ToolMeta[]): string {
  if (entry.message) {
    return entry.kind === "tool_result" && entry.status === "ok"
      ? `${entry.message}`
      : entry.message;
  }
  if (entry.kind === "tool_result") {
    return entry.status === "error" ? "Alat gagal." : "Alat selesai.";
  }
  if (entry.toolName) {
    return toolLabel(entry.toolName, tools);
  }
  return entry.kind === "plan" ? "Rencana pemeriksaan disusun." : "Agen memperbarui status.";
}

function traceEntry(
  entry: TraceEntry,
  tools: ToolMeta[],
): ChatTimelineEntry {
  return {
    id: `trace-${entry.id}`,
    role: "assistant",
    kind: traceKind(entry),
    label: traceLabel(entry, tools),
    body: traceBody(entry, tools),
    tone: traceTone(entry),
    createdAt: entry.startedAt,
  };
}

function anchorFor(
  input: BuildChatTimelineInput,
): string | null {
  if (input.runStartedAt) {
    return input.runStartedAt;
  }
  const timestamps = input.trace
    .map((entry) => entry.startedAt)
    .filter((value): value is string => Boolean(value))
    .sort();
  return timestamps[0] ?? null;
}

/**
 * Menggabungkan pesan pengguna, balasan agen, dan jejak kerja agen menjadi
 * satu linimasa obrolan yang urut waktu. Murni supaya mudah diuji.
 */
export function buildChatTimeline(
  input: BuildChatTimelineInput,
): ChatTimelineEntry[] {
  const anchor = anchorFor(input);
  const messageEntries = input.messages.map(messageEntry);
  const stepEntries = input.steps.map((step) => ({
    ...stepEntry(step),
    createdAt: anchor,
  }));
  const traceEntries = input.trace
    .filter((entry) => entry.kind !== "plan")
    .map((entry) => traceEntry(entry, input.tools));

  const ordered = [
    ...messageEntries,
    ...stepEntries,
    ...traceEntries,
  ]
    .map((entry, index) => ({ entry, index }))
    .sort((left, right) => {
      const byTime = entryOrder(left.entry, right.entry);
      if (byTime !== 0) {
        return byTime;
      }
      return left.index - right.index;
    });
  const seen = new Set<string>();
  const result: ChatTimelineEntry[] = [];
  for (const item of ordered) {
    if (seen.has(item.entry.id)) {
      continue;
    }
    seen.add(item.entry.id);
    result.push(item.entry);
  }
  return result;
}

export function canStartRunFor(input: {
  hasProject: boolean;
  active: boolean;
  starting: boolean;
  sending: boolean;
  projectStatus?: string | null;
}): boolean {
  if (!input.hasProject || input.active || input.starting || input.sending) {
    return false;
  }
  if (input.projectStatus === "checking" || input.projectStatus === "archived") {
    return false;
  }
  return true;
}

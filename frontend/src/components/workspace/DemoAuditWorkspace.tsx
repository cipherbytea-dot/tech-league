"use client";

import type { ChatMessage } from "@/lib/api/types";
import { DEMO_AGENT_STEPS } from "@/lib/workspace/demo";
import { buildChatTimeline } from "@/lib/workspace/chat";
import type { ChatController } from "@/lib/workspace/chat";
import type {
  WorkspaceScenario,
  WorkspaceTab,
  WorkspaceViewMode,
} from "@/lib/workspace/model";
import { useAuditWorkspace } from "@/lib/workspace/useAuditWorkspace";
import { DEMO_RUN, DEMO_TOOLS } from "@/lib/tracking/demo";

import { AuditWorkspaceScreen } from "./AuditWorkspaceScreen";

const DEMO_CHAT_MESSAGES: ChatMessage[] = [
  {
    id: "demo-chat-1",
    role: "user",
    content: "Periksa margin, sitasi, dan daftar pustaka proposal saya.",
    created_at: "2026-12-12T12:58:00Z",
  },
  {
    id: "demo-chat-2",
    role: "assistant",
    content:
      "Saya sudah memeriksa 15 rujukan dan menyusun 8 temuan. Rinciannya ada di panel sebelah.",
    created_at: "2026-12-12T13:05:00Z",
  },
];

const DEMO_CHAT: ChatController = {
  canSend: false,
  canStartRun: false,
  draft: "",
  entries: buildChatTimeline({
    messages: DEMO_CHAT_MESSAGES,
    runStartedAt: DEMO_RUN.started_at,
    steps: DEMO_AGENT_STEPS,
    tools: DEMO_TOOLS,
    trace: [],
  }),
  error: null,
  inputDisabled: true,
  loading: false,
  readOnlyNote: "Mode demo menampilkan percakapan contoh.",
  sending: false,
  setDraft: () => undefined,
  startLabel: "Mulai Pemeriksaan",
  startRun: () => undefined,
  starting: false,
  submit: () => undefined,
};

interface DemoAuditWorkspaceProps {
  projectId: string;
  initialTab: WorkspaceTab;
  scenario: WorkspaceScenario;
  view: WorkspaceViewMode;
  onViewChange: (view: WorkspaceViewMode) => void;
}

export function DemoAuditWorkspace({
  projectId,
  initialTab,
  scenario,
  view,
  onViewChange,
}: DemoAuditWorkspaceProps) {
  const workspace = useAuditWorkspace({
    events: [],
    initialTab,
    mode: "demo",
    project: null,
    projectId,
    run: null,
    runId: null,
    scenario,
  });

  return (
    <AuditWorkspaceScreen
      chat={DEMO_CHAT}
      onViewChange={onViewChange}
      projectId={projectId}
      view={view}
      workspace={workspace}
    />
  );
}

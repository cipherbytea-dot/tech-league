import type {
  PlanStep,
  PlanStepStatus,
  Run,
  RunError,
  RunEvent,
  RunEventType,
  RunStatus,
} from "@/lib/api/types";

const MAX_EVENTS = 250;
const MAX_TRACE = 200;

export type ConnectionState =
  | "idle"
  | "connecting"
  | "live"
  | "reconnecting"
  | "polling"
  | "closed"
  | "error";

export type TraceStatus = "running" | "ok" | "error" | "info";

export interface RunProgress {
  checkedRefs: number | null;
  totalRefs: number | null;
  etaSeconds: number | null;
}

export interface TraceEntry {
  id: string;
  seq: number;
  kind: RunEventType;
  toolName: string | null;
  message: string | null;
  status: TraceStatus;
  startedAt: string;
  finishedAt: string | null;
  durationMs: number | null;
  progress: Partial<RunProgress> | null;
}

export interface TrackingState {
  run: Run | null;
  plan: PlanStep[];
  trace: TraceEntry[];
  events: RunEvent[];
  status: RunStatus | null;
  pendingApproval: boolean;
  progress: RunProgress;
  llmDegraded: boolean;
  error: RunError | null;
  lastSeq: number;
  connection: ConnectionState;
  loading: boolean;
  loadError: string | null;
}

export type TrackingAction =
  | { type: "loading" }
  | { type: "load_error"; message: string }
  | { type: "reset"; run: Run }
  | { type: "run"; run: Run }
  | { type: "event"; event: RunEvent }
  | { type: "connection"; connection: ConnectionState }
  | { type: "cancel_requested" }
  | { type: "cancel_failed"; message: string };

const EMPTY_PROGRESS: RunProgress = {
  checkedRefs: null,
  totalRefs: null,
  etaSeconds: null,
};

export const initialTrackingState: TrackingState = {
  run: null,
  plan: [],
  trace: [],
  events: [],
  status: null,
  pendingApproval: false,
  progress: EMPTY_PROGRESS,
  llmDegraded: false,
  error: null,
  lastSeq: 0,
  connection: "idle",
  loading: true,
  loadError: null,
};

const PLAN_STEP_STATUSES: readonly PlanStepStatus[] = [
  "pending",
  "running",
  "done",
  "skipped",
];

const RUN_STATUSES: readonly RunStatus[] = [
  "queued",
  "running",
  "awaiting_approval",
  "completed",
  "rejected",
  "failed",
  "cancelled",
];

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function toNumber(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function toPlanStepStatus(value: unknown): PlanStepStatus | null {
  return typeof value === "string" &&
    (PLAN_STEP_STATUSES as readonly string[]).includes(value)
    ? (value as PlanStepStatus)
    : null;
}

export function parseRunStatus(value: unknown): RunStatus | null {
  return typeof value === "string" &&
    (RUN_STATUSES as readonly string[]).includes(value)
    ? (value as RunStatus)
    : null;
}

export function isTerminalRunStatus(status: RunStatus | null): boolean {
  return (
    status === "completed" ||
    status === "rejected" ||
    status === "failed" ||
    status === "cancelled"
  );
}

export function isActiveRunStatus(status: RunStatus | null): boolean {
  return (
    status === "queued" ||
    status === "running" ||
    status === "awaiting_approval"
  );
}

export function normalizePlan(value: unknown): PlanStep[] {
  if (!Array.isArray(value)) {
    return [];
  }

  return value
    .map((item) => {
      if (!isRecord(item)) {
        return null;
      }

      const step = toNumber(item.step);
      if (step === null) {
        return null;
      }

      if (typeof item.action !== "string" || typeof item.label !== "string") {
        return null;
      }

      const reason =
        typeof item.reason === "string" && item.reason.trim()
          ? item.reason
          : undefined;
      const estimatedMs = toNumber(item.estimated_ms);
      const estimate =
        estimatedMs !== null && estimatedMs >= 0
          ? Math.round(estimatedMs)
          : undefined;
      const skipReason =
        typeof item.skip_reason === "string" && item.skip_reason.trim()
          ? item.skip_reason
          : undefined;

      return {
        action: item.action,
        label: item.label,
        status: toPlanStepStatus(item.status) ?? "pending",
        step,
        ...(reason ? { reason } : {}),
        ...(estimate !== undefined ? { estimated_ms: estimate } : {}),
        ...(skipReason ? { skip_reason: skipReason } : {}),
      };
    })
    .filter((item): item is PlanStep => item !== null);
}

function byStep(left: PlanStep, right: PlanStep): number {
  return left.step - right.step;
}

function isFullPlanPayload(items: unknown[]): boolean {
  return (
    items.length > 0 &&
    items.every(
      (item) =>
        isRecord(item) &&
        typeof item.action === "string" &&
        typeof item.label === "string" &&
        toNumber(item.step) !== null,
    )
  );
}

function withSkipReason(
  entry: PlanStep,
  status: PlanStepStatus,
  skipReason: string | undefined,
): PlanStep {
  const next: PlanStep = { ...entry, status };
  if (status === "skipped" && skipReason) {
    next.skip_reason = skipReason;
  } else {
    delete next.skip_reason;
  }
  return next;
}

function patchPlanStep(
  plan: PlanStep[],
  item: Record<string, unknown>,
  step: number,
  status: PlanStepStatus,
): PlanStep[] {
  const action = typeof item.action === "string" ? item.action : null;
  const label = typeof item.label === "string" ? item.label : null;
  const skipReason =
    typeof item.skip_reason === "string" && item.skip_reason.trim()
      ? item.skip_reason
      : undefined;
  const exists = plan.some((entry) => entry.step === step);

  if (!exists && action !== null && label !== null) {
    return [
      ...plan,
      {
        action,
        label,
        status,
        step,
        ...(status === "skipped" && skipReason
          ? { skip_reason: skipReason }
          : {}),
      },
    ].sort(byStep);
  }

  return plan.map((entry) =>
    entry.step === step
      ? withSkipReason(
          {
            ...entry,
            action: action ?? entry.action,
            label: label ?? entry.label,
          },
          status,
          skipReason,
        )
      : entry,
  );
}

function patchPlan(plan: PlanStep[], items: unknown[]): PlanStep[] {
  let next = plan;
  let changed = false;

  for (const item of items) {
    if (!isRecord(item)) {
      continue;
    }
    const step = toNumber(item.step);
    const status = toPlanStepStatus(item.status);
    if (step === null || status === null) {
      continue;
    }
    changed = true;
    next = patchPlanStep(next, item, step, status);
  }

  return changed ? next : plan;
}

function applyPlanPayload(
  plan: PlanStep[],
  payload: Record<string, unknown>,
): PlanStep[] {
  if (Array.isArray(payload.plan) && isFullPlanPayload(payload.plan)) {
    return normalizePlan(payload.plan).sort(byStep);
  }

  const items = Array.isArray(payload.plan) ? payload.plan : [payload];
  return patchPlan(plan, items);
}

function extractProgress(
  payload: Record<string, unknown>,
): Partial<RunProgress> {
  // ETA dan hitungan rujukan adalah medan aditif panel 2.6; bila APIP belum
  // mengirimnya, nilainya tetap null dan UI tidak mengarang angka.
  const result: Partial<RunProgress> = {};
  const progress = isRecord(payload.progress) ? payload.progress : payload;

  const checkedRefs =
    toNumber(progress.checked_refs) ?? toNumber(progress.checkedRefs);
  const totalRefs =
    toNumber(progress.total_refs) ?? toNumber(progress.totalRefs);
  const etaSeconds =
    toNumber(payload.eta_seconds) ?? toNumber(progress.eta_seconds);

  if (checkedRefs !== null) {
    result.checkedRefs = checkedRefs;
  }
  if (totalRefs !== null) {
    result.totalRefs = totalRefs;
  }
  if (etaSeconds !== null) {
    result.etaSeconds = etaSeconds;
  }

  return result;
}

function mergeProgress(
  current: RunProgress,
  patch: Partial<RunProgress>,
): RunProgress {
  return {
    checkedRefs:
      patch.checkedRefs === undefined ? current.checkedRefs : patch.checkedRefs,
    totalRefs:
      patch.totalRefs === undefined ? current.totalRefs : patch.totalRefs,
    etaSeconds:
      patch.etaSeconds === undefined ? current.etaSeconds : patch.etaSeconds,
  };
}

function extractError(payload: Record<string, unknown>): RunError | null {
  const error = isRecord(payload.error) ? payload.error : payload;
  if (typeof error.code !== "string") {
    return null;
  }

  return {
    code: error.code,
    message:
      typeof error.message === "string"
        ? error.message
        : "Terjadi galat saat menjalankan pemeriksaan.",
    retryable: error.retryable === true,
  };
}

function toolResultStatus(payload: Record<string, unknown>): TraceStatus {
  if (payload.status === "error" || payload.ok === false) {
    return "error";
  }
  return "ok";
}

function traceEntryFromEvent(event: RunEvent): TraceEntry {
  return {
    id: `event-${event.seq}`,
    seq: event.seq,
    kind: event.type,
    toolName: event.tool_name,
    message: event.message,
    status: event.type === "error" ? "error" : "info",
    startedAt: event.created_at,
    finishedAt: null,
    durationMs: null,
    progress: null,
  };
}

function appendTrace(trace: TraceEntry[], entry: TraceEntry): TraceEntry[] {
  return [...trace, entry].slice(-MAX_TRACE);
}

function appendTraceEntry(
  state: TrackingState,
  event: RunEvent,
): TrackingState {
  return {
    ...state,
    trace: appendTrace(state.trace, traceEntryFromEvent(event)),
  };
}

function applyToolCall(state: TrackingState, event: RunEvent): TrackingState {
  const entry: TraceEntry = {
    ...traceEntryFromEvent(event),
    id: `tool-${event.seq}`,
    status: "running",
  };

  return { ...state, trace: appendTrace(state.trace, entry) };
}

function matchToolResult(
  trace: TraceEntry[],
  event: RunEvent,
  status: TraceStatus,
  durationMs: number | null,
  progress: Partial<RunProgress>,
): { matched: boolean; trace: TraceEntry[] } {
  let matched = false;

  const next = trace.map((entry) => {
    if (
      matched ||
      entry.status !== "running" ||
      entry.toolName !== event.tool_name
    ) {
      return entry;
    }

    matched = true;
    return {
      ...entry,
      status,
      message: event.message ?? entry.message,
      finishedAt: event.created_at,
      durationMs,
      progress,
    };
  });

  return { matched, trace: next };
}

function applyToolResult(
  state: TrackingState,
  event: RunEvent,
): TrackingState {
  const progressPatch = extractProgress(event.payload);
  const status = toolResultStatus(event.payload);
  const durationMs = toNumber(event.payload.duration_ms);
  const match = matchToolResult(
    state.trace,
    event,
    status,
    durationMs,
    progressPatch,
  );

  const trace = match.matched
    ? match.trace
    : [
        ...match.trace,
        {
          ...traceEntryFromEvent(event),
          status,
          finishedAt: event.created_at,
          durationMs,
          progress: progressPatch,
        },
      ];

  return {
    ...state,
    trace: trace.slice(-MAX_TRACE),
    progress: mergeProgress(state.progress, progressPatch),
  };
}

function applyGateEvent(state: TrackingState, event: RunEvent): TrackingState {
  return {
    ...appendTraceEntry(state, event),
    pendingApproval: true,
    status: "awaiting_approval",
    progress: { ...state.progress, etaSeconds: null },
  };
}

function applyStatusEvent(state: TrackingState, event: RunEvent): TrackingState {
  const status = parseRunStatus(event.payload.status);
  const terminal = isTerminalRunStatus(status);
  const progress = mergeProgress(
    state.progress,
    extractProgress(event.payload),
  );
  const degraded =
    event.payload.kind === "llm_degraded" && event.payload.degraded === true;

  return {
    ...appendTraceEntry(state, event),
    pendingApproval: status === null ? state.pendingApproval : status === "awaiting_approval",
    status: status ?? state.status,
    connection: terminal ? "closed" : state.connection,
    progress: terminal ? { ...progress, etaSeconds: null } : progress,
    llmDegraded: degraded ? true : state.llmDegraded,
  };
}

function applyErrorEvent(state: TrackingState, event: RunEvent): TrackingState {
  return {
    ...appendTraceEntry(state, event),
    error: extractError(event.payload) ?? state.error,
  };
}

function applyEvent(state: TrackingState, event: RunEvent): TrackingState {
  if (event.seq <= state.lastSeq) {
    return state;
  }

  const next: TrackingState = {
    ...state,
    lastSeq: event.seq,
    events: [...state.events, event].slice(-MAX_EVENTS),
  };

  switch (event.type) {
    case "plan": {
      return { ...next, plan: applyPlanPayload(state.plan, event.payload) };
    }
    case "tool_call": {
      return applyToolCall(next, event);
    }
    case "tool_result": {
      return applyToolResult(next, event);
    }
    case "gate": {
      return applyGateEvent(next, event);
    }
    case "status": {
      return applyStatusEvent(next, event);
    }
    case "error": {
      return applyErrorEvent(next, event);
    }
    case "finding": {
      return appendTraceEntry(next, event);
    }
    case "thought": {
      return appendTraceEntry(next, event);
    }
    default: {
      return next;
    }
  }
}

export function trackingReducer(
  state: TrackingState,
  action: TrackingAction,
): TrackingState {
  switch (action.type) {
    case "loading": {
      return { ...state, loading: true, loadError: null };
    }
    case "load_error": {
      return {
        ...state,
        loading: false,
        loadError: action.message,
        connection: "error",
      };
    }
    case "reset": {
      return {
        ...initialTrackingState,
        run: action.run,
        plan: normalizePlan(action.run.plan),
        status: action.run.status,
        pendingApproval: action.run.status === "awaiting_approval",
        error: action.run.error,
        loading: false,
        connection: "connecting",
      };
    }
    case "run": {
      const plan = normalizePlan(action.run.plan);
      return {
        ...state,
        run: action.run,
        plan: plan.length > 0 ? plan : state.plan,
        status: action.run.status,
        pendingApproval: action.run.status === "awaiting_approval",
        error: action.run.error ?? state.error,
        connection: isTerminalRunStatus(action.run.status)
          ? "closed"
          : state.connection,
      };
    }
    case "event": {
      return applyEvent(state, action.event);
    }
    case "connection": {
      return { ...state, connection: action.connection };
    }
    case "cancel_requested": {
      return {
        ...state,
        status: "cancelled",
        connection: "closed",
        progress: { ...state.progress, etaSeconds: null },
        run: state.run
          ? {
              ...state.run,
              status: "cancelled",
              finished_at: new Date().toISOString(),
            }
          : null,
      };
    }
    case "cancel_failed": {
      return {
        ...state,
        error: {
          code: "CANCEL_FAILED",
          message: action.message,
          retryable: true,
        },
      };
    }
    default: {
      return state;
    }
  }
}

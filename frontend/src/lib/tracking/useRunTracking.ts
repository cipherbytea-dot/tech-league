"use client";

import type { Dispatch } from "react";
import { useCallback, useEffect, useReducer, useRef, useState } from "react";

import { ApiError } from "@/lib/api/client";
import {
  cancelRun,
  getProject,
  getRun,
  getToolMeta,
  listRunEvents,
} from "@/lib/api/runs";
import type { ProjectDetail, RunEvent, ToolMeta } from "@/lib/api/types";
import {
  DEMO_PROJECT,
  DEMO_RUN,
  DEMO_SCRIPT,
  DEMO_TOOLS,
  type DemoScriptStep,
} from "@/lib/tracking/demo";
import {
  initialTrackingState,
  isTerminalRunStatus,
  parseRunStatus,
  trackingReducer,
  type TrackingAction,
  type TrackingState,
} from "@/lib/tracking/reducer";
import { readRunEventStream } from "@/lib/tracking/sse";

const EVENT_PAGE_SIZE = 100;
const MAX_EVENT_PAGES = 20;
const MAX_STREAM_FAILURES = 3;
const POLL_INTERVAL_MS = 2000;
const MAX_POLL_FAILURES = 5;

interface UseRunTrackingOptions {
  projectId: string;
  runId?: string | null;
  demo: boolean;
}

export interface UseRunTrackingResult {
  project: ProjectDetail | null;
  tools: ToolMeta[];
  state: TrackingState;
  cancel: () => Promise<void>;
  retry: () => void;
}

interface TransportContext {
  runId: string;
  signal: AbortSignal;
  dispatch: Dispatch<TrackingAction>;
  onEvent: (event: RunEvent) => void;
}

interface StreamResult {
  lastSeq: number;
  terminal: boolean;
}

function wait(ms: number, signal: AbortSignal): Promise<void> {
  return new Promise((resolve) => {
    if (signal.aborted) {
      resolve();
      return;
    }

    const timeout = window.setTimeout(() => {
      signal.removeEventListener("abort", handleAbort);
      resolve();
    }, ms);

    function handleAbort() {
      window.clearTimeout(timeout);
      resolve();
    }

    signal.addEventListener("abort", handleAbort, { once: true });
  });
}

function backoffMs(failures: number): number {
  return Math.min(1000 * 2 ** Math.max(0, failures - 1), 15000);
}

function toMessage(error: unknown): string {
  if (error instanceof ApiError) {
    return error.message;
  }
  if (error instanceof Error && error.name === "AbortError") {
    return "";
  }
  if (error instanceof TypeError) {
    return "Tidak dapat menghubungi server. Periksa koneksi lalu coba lagi.";
  }
  return "Terjadi galat saat memuat pemeriksaan.";
}

async function refreshRun(
  runId: string,
  dispatch: Dispatch<TrackingAction>,
): Promise<void> {
  try {
    const run = await getRun(runId);
    dispatch({ type: "run", run });
  } catch {
    // Angka ringkasan bukan jalur kritis; aliran utama tetap berjalan.
  }
}

async function loadProject(
  projectId: string,
): Promise<{ project: ProjectDetail; tools: ToolMeta[] }> {
  const [project, toolList] = await Promise.all([
    getProject(projectId),
    getToolMeta().catch(() => ({ items: [] as ToolMeta[] })),
  ]);
  return { project, tools: toolList.items };
}

async function loadExistingEvents(
  runId: string,
  onEvent: (event: RunEvent) => void,
  signal: AbortSignal,
): Promise<number> {
  let lastSeq = 0;

  for (let pageIndex = 0; pageIndex < MAX_EVENT_PAGES; pageIndex += 1) {
    if (signal.aborted) {
      break;
    }

    const page = await listRunEvents(runId, lastSeq, EVENT_PAGE_SIZE);
    if (page.items.length === 0) {
      break;
    }

    for (const event of page.items) {
      lastSeq = Math.max(lastSeq, event.seq);
      onEvent(event);
    }

    if (page.items.length < EVENT_PAGE_SIZE) {
      break;
    }
  }

  return lastSeq;
}

async function playDemoScript(
  script: DemoScriptStep[],
  onEvent: (event: RunEvent) => void,
  signal: AbortSignal,
): Promise<void> {
  for (const step of script) {
    await wait(step.delayMs, signal);
    if (signal.aborted) {
      return;
    }
    onEvent(step.event);
  }
}

function noteEvent(context: TransportContext, event: RunEvent): boolean {
  context.onEvent(event);

  if (event.type === "status") {
    const status = parseRunStatus(event.payload.status);
    if (isTerminalRunStatus(status)) {
      return true;
    }
    void refreshRun(context.runId, context.dispatch);
  }
  if (event.type === "gate") {
    void refreshRun(context.runId, context.dispatch);
  }
  return false;
}

async function streamOnce(
  context: TransportContext,
  fromSeq: number,
): Promise<StreamResult> {
  let lastSeq = fromSeq;

  try {
    for await (const event of readRunEventStream(
      context.runId,
      lastSeq,
      context.signal,
    )) {
      lastSeq = Math.max(lastSeq, event.seq);
      if (noteEvent(context, event)) {
        return { lastSeq, terminal: true };
      }
    }
    return { lastSeq, terminal: false };
  } catch {
    return { lastSeq, terminal: false };
  }
}

async function streamUntilTerminal(
  context: TransportContext,
  fromSeq: number,
): Promise<StreamResult | null> {
  let lastSeq = fromSeq;
  let failures = 0;

  while (!context.signal.aborted) {
    context.dispatch({
      type: "connection",
      connection: failures === 0 ? "live" : "reconnecting",
    });

    const result = await streamOnce(context, lastSeq);
    lastSeq = result.lastSeq;

    if (result.terminal) {
      void refreshRun(context.runId, context.dispatch);
      context.dispatch({ type: "connection", connection: "closed" });
      return { lastSeq, terminal: true };
    }
    if (context.signal.aborted) {
      return null;
    }

    failures += 1;
    if (failures >= MAX_STREAM_FAILURES) {
      return { lastSeq, terminal: false };
    }
    await wait(backoffMs(failures), context.signal);
  }

  return null;
}

async function pollUntilTerminal(
  context: TransportContext,
  fromSeq: number,
): Promise<void> {
  let lastSeq = fromSeq;
  let failures = 0;

  while (!context.signal.aborted) {
    await wait(POLL_INTERVAL_MS, context.signal);
    if (context.signal.aborted) {
      return;
    }

    try {
      const page = await listRunEvents(
        context.runId,
        lastSeq,
        EVENT_PAGE_SIZE,
      );
      for (const event of page.items) {
        lastSeq = Math.max(lastSeq, event.seq);
        context.onEvent(event);
      }

      const run = await getRun(context.runId);
      context.dispatch({ type: "run", run });
      if (isTerminalRunStatus(run.status)) {
        context.dispatch({ type: "connection", connection: "closed" });
        return;
      }
      failures = 0;
    } catch (error) {
      failures += 1;
      if (failures >= MAX_POLL_FAILURES) {
        context.dispatch({ type: "load_error", message: toMessage(error) });
        return;
      }
    }
  }
}

async function startLive(context: TransportContext): Promise<void> {
  const initialRun = await getRun(context.runId);
  if (context.signal.aborted) {
    return;
  }
  context.dispatch({ type: "reset", run: initialRun });

  const lastSeq = await loadExistingEvents(
    context.runId,
    context.onEvent,
    context.signal,
  );
  if (context.signal.aborted) {
    return;
  }
  if (isTerminalRunStatus(initialRun.status)) {
    context.dispatch({ type: "connection", connection: "closed" });
    return;
  }

  const streamed = await streamUntilTerminal(context, lastSeq);
  if (!streamed) {
    return;
  }
  if (streamed.terminal) {
    return;
  }

  context.dispatch({ type: "connection", connection: "polling" });
  await pollUntilTerminal(context, streamed.lastSeq);
}

async function startDemo(
  dispatch: Dispatch<TrackingAction>,
  onEvent: (event: RunEvent) => void,
  signal: AbortSignal,
): Promise<void> {
  dispatch({ type: "reset", run: DEMO_RUN });
  await playDemoScript(DEMO_SCRIPT, onEvent, signal);
  if (!signal.aborted) {
    dispatch({ type: "connection", connection: "closed" });
  }
}

export function useRunTracking({
  projectId,
  runId,
  demo,
}: UseRunTrackingOptions): UseRunTrackingResult {
  const [state, dispatch] = useReducer(
    trackingReducer,
    initialTrackingState,
  );
  const [project, setProject] = useState<ProjectDetail | null>(
    demo ? DEMO_PROJECT : null,
  );
  const [tools, setTools] = useState<ToolMeta[]>(demo ? DEMO_TOOLS : []);
  const [attempt, setAttempt] = useState(0);
  const transportRef = useRef<AbortController | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    transportRef.current = controller;

    function onEvent(event: RunEvent) {
      dispatch({ type: "event", event });
    }

    async function start() {
      dispatch({ type: "loading" });

      if (demo) {
        setProject(DEMO_PROJECT);
        setTools(DEMO_TOOLS);
        await startDemo(dispatch, onEvent, controller.signal);
        return;
      }

      try {
        const loaded = await loadProject(projectId);
        if (controller.signal.aborted) {
          return;
        }
        setProject(loaded.project);
        setTools(loaded.tools);

        const targetRunId = runId ?? loaded.project.latest_run_id;
        if (!targetRunId) {
          dispatch({
            type: "load_error",
            message: "Belum ada pemeriksaan untuk proyek ini.",
          });
          return;
        }

        await startLive({
          dispatch,
          onEvent,
          runId: targetRunId,
          signal: controller.signal,
        });
      } catch (error) {
        if (controller.signal.aborted) {
          return;
        }
        const message = toMessage(error);
        if (message) {
          dispatch({ type: "load_error", message });
        }
      }
    }

    void start();

    return () => {
      controller.abort();
      if (transportRef.current === controller) {
        transportRef.current = null;
      }
    };
  }, [attempt, demo, projectId, runId]);

  const cancel = useCallback(async () => {
    const targetRunId = runId ?? state.run?.id;
    if (!targetRunId) {
      return;
    }

    if (demo) {
      transportRef.current?.abort();
      dispatch({ type: "cancel_requested" });
      return;
    }

    try {
      await cancelRun(targetRunId);
      transportRef.current?.abort();
      dispatch({ type: "cancel_requested" });
    } catch (error) {
      dispatch({ type: "cancel_failed", message: toMessage(error) });
    }
  }, [demo, runId, state.run?.id]);

  const retry = useCallback(() => {
    setAttempt((value) => value + 1);
  }, []);

  return { cancel, project, retry, state, tools };
}

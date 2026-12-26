"use client";

import { useEffect, useRef } from "react";

import type { ToolMeta } from "@/lib/api/types";
import { prefersReducedMotion, scrollBehaviorFor } from "@/lib/motion";
import { formatToolDuration, formatWibTime } from "@/lib/tracking/format";
import { toolLabel, toolTag } from "@/lib/tracking/labels";
import type {
  ConnectionState,
  TraceEntry,
} from "@/lib/tracking/reducer";

const CONNECTION_LABELS: Record<ConnectionState, string> = {
  idle: "Siap",
  connecting: "Menyambung",
  live: "Live",
  reconnecting: "Menyambung ulang",
  polling: "Polling",
  closed: "Selesai",
  error: "Terputus",
};

const KIND_TAGS: Record<string, string> = {
  plan: "RENCANA",
  finding: "TEMUAN",
  gate: "PERSETUJUAN",
  status: "STATUS",
  error: "GALAT",
  thought: "PENALARAN",
};

interface TraceLogProps {
  trace: TraceEntry[];
  tools: ToolMeta[];
  connection: ConnectionState;
}

function entryTag(entry: TraceEntry): string {
  if (entry.toolName) {
    return toolTag(entry.toolName);
  }
  return KIND_TAGS[entry.kind] ?? "PROSES";
}

export function TraceLog({ trace, tools, connection }: TraceLogProps) {
  const listRef = useRef<HTMLOListElement>(null);

  useEffect(() => {
    const list = listRef.current;
    if (list) {
      const behavior = scrollBehaviorFor(prefersReducedMotion());
      list.scrollTo({ behavior, top: list.scrollHeight });
    }
  }, [trace.length]);

  return (
    <section
      aria-labelledby="trace-title"
      className="card-surface overflow-hidden"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-outline-variant bg-surface-container-low px-gutter-md py-gutter-md sm:px-gutter-lg">
        <h2 className="text-title-lg" id="trace-title">
          Jejak Pelacakan Langsung
        </h2>
        <p className="text-label-md text-on-surface-variant">
          {CONNECTION_LABELS[connection]}
          <span aria-hidden="true"> · </span>
          <span className="font-mono text-mono-sm">Preflight Log</span>
        </p>
      </div>

      {trace.length === 0 ? (
        <p className="px-gutter-md py-gutter-lg text-body-md text-on-surface-variant sm:px-gutter-lg">
          Belum ada jejak. Baris muncul saat agen memanggil alat.
        </p>
      ) : (
        <ol
          aria-live="polite"
          className="max-h-[420px] overflow-y-auto"
          ref={listRef}
        >
          {trace.map((entry) => (
            <li
              className="animate-slide-in-8 flex flex-col gap-1 border-b border-outline-variant px-gutter-md py-2.5 text-body-md last:border-b-0 sm:flex-row sm:gap-gutter-md sm:px-gutter-lg"
              key={entry.id}
            >
              <time
                className="shrink-0 font-mono text-mono-sm tabular-nums text-on-surface-variant"
                dateTime={entry.startedAt}
              >
                {formatWibTime(entry.startedAt)}
              </time>
              <span className="w-fit shrink-0 font-mono text-label-sm uppercase text-on-surface-variant">
                {entryTag(entry)}
              </span>
              <span
                className={
                  entry.kind === "thought"
                    ? "min-w-0 flex-1 italic text-primary"
                    : entry.status === "error"
                      ? "min-w-0 flex-1 text-error"
                      : "min-w-0 flex-1"
                }
              >
                {entry.message ?? toolLabel(entry.toolName, tools)}
              </span>
              {entry.durationMs !== null ? (
                <span className="shrink-0 font-mono text-mono-sm tabular-nums text-on-surface-variant sm:ml-auto">
                  {formatToolDuration(entry.durationMs)}
                </span>
              ) : null}
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}

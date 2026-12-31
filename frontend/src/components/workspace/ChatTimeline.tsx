"use client";

import { useEffect, useRef } from "react";

import { prefersReducedMotion, scrollBehaviorFor } from "@/lib/motion";
import type { ChatTimelineEntry } from "@/lib/workspace/chat";

import { ChatEntryItem } from "./ChatEntryItem";

interface ChatTimelineProps {
  entries: ChatTimelineEntry[];
}

export function ChatTimeline({ entries }: ChatTimelineProps) {
  const listRef = useRef<HTMLOListElement>(null);

  useEffect(() => {
    const list = listRef.current;
    if (list) {
      list.scrollTo({
        behavior: scrollBehaviorFor(prefersReducedMotion()),
        top: list.scrollHeight,
      });
    }
  }, [entries.length]);

  if (entries.length === 0) {
    return (
      <div className="flex min-h-0 flex-1 items-center justify-center px-4 py-10 text-center">
        <p className="max-w-[360px] text-body-md text-on-surface-variant">
          Ceritakan fokus pemeriksaan Anda. Agen akan menyusun rencana, memanggil
          alat, dan menampilkan temuan di percakapan ini.
        </p>
      </div>
    );
  }

  return (
    <ol
      aria-label="Linimasa percakapan"
      aria-live="polite"
      className="min-h-0 flex-1 space-y-3 overflow-y-auto overscroll-contain px-4 py-4 sm:px-5"
      ref={listRef}
      tabIndex={0}
    >
      {entries.map((entry) => (
        <ChatEntryItem entry={entry} key={entry.id} />
      ))}
    </ol>
  );
}

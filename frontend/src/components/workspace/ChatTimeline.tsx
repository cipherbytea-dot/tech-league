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
      <div className="flex flex-1 items-center justify-center px-4 py-10 text-center">
        <p className="max-w-[360px] text-body-md text-on-surface-variant">
          Ceritakan fokus pemeriksaan Anda. Agen akan menyusun rencana, memanggil
          alat, dan menampilkan temuan di percakapan ini.
        </p>
      </div>
    );
  }

  return (
    <ol
      aria-live="polite"
      className="flex-1 space-y-3 overflow-y-auto px-4 py-4 sm:px-5"
      ref={listRef}
    >
      {entries.map((entry) => (
        <ChatEntryItem entry={entry} key={entry.id} />
      ))}
    </ol>
  );
}

import type { ChatController } from "@/lib/workspace/chat";

import { ChatComposer } from "./ChatComposer";
import { ChatTimeline } from "./ChatTimeline";

interface ChatPanelProps {
  chat: ChatController;
  title?: string;
}

export function ChatPanel({ chat, title = "Percakapan Agen" }: ChatPanelProps) {
  return (
    <section
      aria-labelledby="workspace-chat-title"
      className="card-surface flex min-h-[520px] flex-col overflow-hidden"
    >
      <div className="flex items-baseline justify-between gap-2 border-b border-outline-variant bg-surface-container-low px-4 py-3 sm:px-5">
        <h2 className="text-title-md" id="workspace-chat-title">
          {title}
        </h2>
        <span className="font-mono text-mono-sm text-on-surface-variant">
          {chat.sending || chat.starting ? "Memproses..." : "Siap"}
        </span>
      </div>
      {chat.loading ? (
        <div className="flex flex-1 items-center justify-center p-6">
          <p className="text-body-md text-on-surface-variant">Memuat percakapan...</p>
        </div>
      ) : (
        <ChatTimeline entries={chat.entries} />
      )}
      <ChatComposer chat={chat} />
    </section>
  );
}

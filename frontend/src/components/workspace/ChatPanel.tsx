import type { ChatController } from "@/lib/workspace/chat";

import { ChatComposer } from "./ChatComposer";
import { ChatTimeline } from "./ChatTimeline";

interface ChatPanelProps {
  chat: ChatController;
  title?: string;
}

export function ChatPanel({ chat, title = "Percakapan Agen" }: ChatPanelProps) {
  return (
    <div className="flex min-h-0 flex-1 flex-col bg-surface-container-lowest">
      <h2 className="sr-only" id="workspace-chat-title">
        {title}
      </h2>
      <div className="flex min-h-0 flex-1 flex-col overflow-hidden">
        {chat.loading ? (
          <div className="flex min-h-0 flex-1 items-center justify-center p-6">
            <p className="text-body-md text-on-surface-variant">
              Memuat percakapan...
            </p>
          </div>
        ) : (
          <ChatTimeline entries={chat.entries} />
        )}
      </div>
      <ChatComposer chat={chat} />
    </div>
  );
}

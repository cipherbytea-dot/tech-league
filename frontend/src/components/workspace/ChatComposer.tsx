"use client";

import type { ChatController } from "@/lib/workspace/chat";

interface ChatComposerProps {
  chat: ChatController;
}

export function ChatComposer({ chat }: ChatComposerProps) {
  return (
    <div className="shrink-0 border-t border-outline-variant bg-surface-container-lowest p-3 sm:p-4">
      <label className="sr-only" htmlFor="workspace-chat-input">
        Pesan untuk agen
      </label>
      <textarea
        className="min-h-[72px] w-full resize-none rounded-md border border-outline-variant bg-surface-container-lowest px-3 py-2 text-body-md text-on-surface outline-none transition-colors placeholder:text-on-surface-variant focus:border-primary disabled:opacity-60"
        disabled={chat.inputDisabled}
        id="workspace-chat-input"
        maxLength={2000}
        onChange={(event) => chat.setDraft(event.target.value)}
        onKeyDown={(event) => {
          if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            chat.submit();
          }
        }}
        placeholder="Tulis instruksi atau pertanyaan untuk agen..."
        value={chat.draft}
      />
      {chat.readOnlyNote ? (
        <p className="mt-1 text-body-sm text-on-surface-variant">
          {chat.readOnlyNote}
        </p>
      ) : null}
      {chat.error ? (
        <p className="mt-1 text-body-sm text-error" role="alert">
          {chat.error}
        </p>
      ) : null}
      <div className="mt-2 flex flex-wrap items-center justify-end gap-2">
        <button
          className="rounded-full border border-outline-variant px-4 py-2 text-label-md text-on-surface-variant transition-colors hover:bg-surface-container-low disabled:cursor-not-allowed disabled:opacity-50"
          disabled={!chat.canSend}
          onClick={chat.submit}
          type="button"
        >
          {chat.sending ? "Mengirim..." : "Kirim"}
        </button>
        {chat.canStartRun ? (
          <button
            className="rounded-full bg-primary px-4 py-2 text-label-md text-on-primary transition-colors hover:bg-primary-container disabled:cursor-not-allowed disabled:opacity-60"
            disabled={chat.starting}
            onClick={chat.startRun}
            type="button"
          >
            {chat.starting ? "Memulai..." : chat.startLabel}
          </button>
        ) : null}
      </div>
    </div>
  );
}

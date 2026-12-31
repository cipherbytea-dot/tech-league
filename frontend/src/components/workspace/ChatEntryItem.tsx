import { StatusBadge } from "@/components/tracking/StatusBadge";
import type { ChatTimelineEntry } from "@/lib/workspace/chat";

interface ChatEntryItemProps {
  entry: ChatTimelineEntry;
}

const TONE_CLASS: Record<string, string> = {
  error: "border-error/30 bg-error-container/40",
  neutral: "border-outline-variant bg-surface-container-low",
  primary: "border-primary/25 bg-primary-container/20",
  success: "border-tertiary/30 bg-surface-container-low",
  warning: "border-warning/40 bg-warning-container/30",
};

function messageBubbleClass(entry: ChatTimelineEntry): string {
  if (entry.role === "user") {
    return "ml-auto max-w-[90%] rounded-lg rounded-br-sm bg-primary px-4 py-2.5 text-body-md text-on-primary";
  }
  return "mr-auto max-w-[95%] rounded-lg rounded-bl-sm border border-outline-variant bg-surface-container-lowest px-4 py-2.5 text-body-md text-on-surface";
}

function ActivityEntry({ entry }: ChatEntryItemProps) {
  const toneClass = TONE_CLASS[entry.tone] ?? TONE_CLASS.neutral;
  return (
    <li className={`rounded-md border px-3 py-2 ${toneClass}`}>
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-label-sm uppercase tracking-wide text-on-surface-variant">
          {entry.label}
        </span>
        {entry.kind === "plan" ? (
          <StatusBadge tone={entry.tone}>Langkah</StatusBadge>
        ) : null}
        {entry.kind === "finding" ? (
          <StatusBadge tone={entry.tone}>Temuan</StatusBadge>
        ) : null}
      </div>
      <p className="mt-1 whitespace-pre-wrap text-body-sm text-on-surface">
        {entry.body}
      </p>
    </li>
  );
}

export function ChatEntryItem({ entry }: ChatEntryItemProps) {
  if (entry.kind !== "message") {
    return <ActivityEntry entry={entry} />;
  }
  return (
    <li className={`w-fit ${messageBubbleClass(entry)}`}>
      <p className="whitespace-pre-wrap break-words">{entry.body}</p>
    </li>
  );
}

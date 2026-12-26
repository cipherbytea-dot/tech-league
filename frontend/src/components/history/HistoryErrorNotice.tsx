interface HistoryErrorNoticeProps {
  message: string | null;
  tone?: "error" | "info";
}

export function HistoryErrorNotice({
  message,
  tone = "error",
}: HistoryErrorNoticeProps) {
  if (!message) {
    return null;
  }
  const toneClass =
    tone === "error"
      ? "border-error bg-error-container text-on-error-container"
      : "border-outline-variant bg-surface-container-lowest text-on-surface";
  return (
    <p
      className={`animate-slide-in-8 fixed bottom-4 left-1/2 z-40 w-[calc(100%-2rem)] max-w-xl -translate-x-1/2 rounded-md border px-4 py-3 text-body-sm ${toneClass}`}
      role={tone === "error" ? "alert" : "status"}
    >
      {message}
    </p>
  );
}

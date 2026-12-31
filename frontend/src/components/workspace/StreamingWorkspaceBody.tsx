import { LoadStatusNotices } from "@/components/tracking/LoadStatusNotices";
import { ProducerControls } from "@/components/tracking/ProducerControls";
import { RunErrorNotice } from "@/components/tracking/RunErrorNotice";
import type { ChatController } from "@/lib/workspace/chat";
import type { WorkspaceViewMode } from "@/lib/workspace/model";
import type { TrackingState } from "@/lib/tracking/reducer";

import { ChatPanel } from "./ChatPanel";
import { WorkspaceCard } from "./WorkspaceCard";

interface StreamingWorkspaceBodyProps {
  activeView: WorkspaceViewMode;
  chat: ChatController;
  state: TrackingState;
  active: boolean;
  onCancel: () => Promise<void>;
  onRetry: () => void;
  onViewChange: (view: WorkspaceViewMode) => void;
}

export function StreamingWorkspaceBody({
  activeView,
  chat,
  state,
  active,
  onCancel,
  onRetry,
  onViewChange,
}: StreamingWorkspaceBodyProps) {
  const runError =
    state.error && state.error.code !== "CANCEL_FAILED" ? state.error : null;
  const cancelError =
    state.error?.code === "CANCEL_FAILED" ? state.error.message : null;
  const showNotice = state.loading || Boolean(state.loadError);
  const status =
    chat.sending || chat.starting
      ? "Memproses..."
      : chat.loading
        ? "Memuat..."
        : active
          ? "Berjalan"
          : "Siap";

  return (
    <div className="mt-gutter-xl space-y-gutter-lg">
      {showNotice ? (
        <LoadStatusNotices
          hasRun={Boolean(state.run)}
          loadError={state.loadError}
          loading={state.loading}
          onRetry={onRetry}
        />
      ) : null}
      {runError ? <RunErrorNotice error={runError} onRetry={onRetry} /> : null}
      <WorkspaceCard
        activeView={activeView}
        meta={activeView === "percakapan" ? status : null}
        onViewChange={onViewChange}
      >
        {activeView === "percakapan" ? (
          <ChatPanel chat={chat} />
        ) : (
          <div
            aria-label="Hasil pemeriksaan"
            className="min-h-0 flex-1 space-y-gutter-lg overflow-y-auto overscroll-contain bg-surface p-gutter-md sm:p-gutter-lg"
            tabIndex={0}
          >
            <section className="card-surface p-gutter-md sm:p-gutter-lg">
              <h2 className="text-title-md">
                {state.run
                  ? "Pemeriksaan sedang berjalan"
                  : "Hasil Pemeriksaan"}
              </h2>
              <p className="mt-2 text-body-md text-on-surface-variant">
                {state.run
                  ? "Rencana, penalaran, panggilan alat, dan temuan muncul di tab Percakapan. Panel temuan dan daftar pustaka terbuka setelah pemeriksaan selesai."
                  : "Tulis instruksi di tab Percakapan lalu tekan Mulai Pemeriksaan. Hasil, temuan, daftar pustaka, dan ringkasan pengukuran akan tampil di tab Hasil."}
              </p>
            </section>
            {active ? (
              <ProducerControls
                awaitingApproval={state.status === "awaiting_approval"}
                cancelError={cancelError}
                onCancel={onCancel}
              />
            ) : null}
          </div>
        )}
      </WorkspaceCard>
    </div>
  );
}

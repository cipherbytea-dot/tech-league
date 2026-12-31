import { LoadStatusNotices } from "@/components/tracking/LoadStatusNotices";
import { ProducerControls } from "@/components/tracking/ProducerControls";
import { RunErrorNotice } from "@/components/tracking/RunErrorNotice";
import type { ChatController } from "@/lib/workspace/chat";
import type { TrackingState } from "@/lib/tracking/reducer";

import { ChatPanel } from "./ChatPanel";

interface StreamingWorkspaceBodyProps {
  chat: ChatController;
  state: TrackingState;
  active: boolean;
  onCancel: () => Promise<void>;
  onRetry: () => void;
}

export function StreamingWorkspaceBody({
  chat,
  state,
  active,
  onCancel,
  onRetry,
}: StreamingWorkspaceBodyProps) {
  const runError =
    state.error && state.error.code !== "CANCEL_FAILED" ? state.error : null;
  const cancelError =
    state.error?.code === "CANCEL_FAILED" ? state.error.message : null;
  const showNotice = state.loading || Boolean(state.loadError);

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
      <div className="grid gap-gutter-lg lg:grid-cols-12">
        <div className="lg:col-span-5">
          <ChatPanel chat={chat} />
        </div>
        <div className="space-y-gutter-lg lg:col-span-7">
          <section className="card-surface p-gutter-md sm:p-gutter-lg">
            <h2 className="text-title-md">
              {state.run ? "Pemeriksaan sedang berjalan" : "Hasil Pemeriksaan"}
            </h2>
            <p className="mt-2 text-body-md text-on-surface-variant">
              {state.run
                ? "Rencana, penalaran, panggilan alat, dan temuan muncul di percakapan sebelah kiri. Panel temuan dan daftar pustaka terbuka setelah pemeriksaan selesai."
                : "Tulis instruksi di percakapan lalu tekan Mulai Pemeriksaan. Hasil, temuan, daftar pustaka, dan ringkasan pengukuran akan tampil di panel ini."}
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
      </div>
    </div>
  );
}

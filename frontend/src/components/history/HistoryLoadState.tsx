interface HistoryLoadStateProps {
  loading: boolean;
  error: string | null;
  onRetry: () => void;
}

export function HistoryLoadState({
  loading,
  error,
  onRetry,
}: HistoryLoadStateProps) {
  if (loading) {
    return (
      <div className="mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl">
        <div className="card-surface space-y-3 p-gutter-md" role="status">
          <p className="text-body-md text-on-surface-variant">
            Memuat riwayat proyek...
          </p>
          <div aria-hidden="true" className="space-y-2">
            <div className="skeleton h-3 w-2/3" />
            <div className="skeleton h-3 w-full" />
            <div className="skeleton h-3 w-5/6" />
          </div>
        </div>
      </div>
    );
  }
  if (error) {
    return (
      <div className="mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl">
        <div className="card-surface border-error p-gutter-md" role="alert">
          <p className="text-body-md text-error">{error}</p>
          <button
            className="mt-3 rounded-full border border-outline px-4 py-1.5 text-label-md text-primary hover:bg-surface-container-low"
            onClick={onRetry}
            type="button"
          >
            Coba lagi
          </button>
        </div>
      </div>
    );
  }
  return null;
}

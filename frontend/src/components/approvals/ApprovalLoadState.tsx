interface ApprovalLoadStateProps {
  loading: boolean;
  error: string | null;
  onRetry: () => void;
}

export function ApprovalLoadState({
  loading,
  error,
  onRetry,
}: ApprovalLoadStateProps) {
  return (
    <div className="mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl">
      <div className="card-surface p-gutter-lg">
        {loading ? (
          <div className="space-y-3" role="status">
            <p className="text-body-md text-on-surface-variant">
              Memuat data persetujuan...
            </p>
            <div aria-hidden="true" className="space-y-2">
              <div className="skeleton h-3 w-2/3" />
              <div className="skeleton h-3 w-full" />
              <div className="skeleton h-3 w-5/6" />
            </div>
          </div>
        ) : (
          <div className="space-y-gutter-md" role="alert">
            <p className="text-body-md text-error">
              {error ?? "Data persetujuan tidak dapat dimuat."}
            </p>
            <button
              className="rounded-full border border-outline-variant px-5 py-2 text-label-lg text-on-surface-variant transition-colors duration-100 ease-out hover:bg-surface-container-low"
              onClick={onRetry}
              type="button"
            >
              Coba lagi
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

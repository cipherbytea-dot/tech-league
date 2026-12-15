interface PanelLoadingProps {
  message: string;
}

export function WorkspacePanelLoading({ message }: PanelLoadingProps) {
  return (
    <div
      aria-busy="true"
      aria-label={message}
      className="space-y-2 p-gutter-lg"
    >
      <p className="text-body-sm text-on-surface-variant">{message}</p>
      <div aria-hidden="true" className="space-y-2 pt-1">
        <div className="h-3 w-2/3 rounded-sm bg-surface-container-high" />
        <div className="h-3 w-full rounded-sm bg-surface-container-high" />
        <div className="h-3 w-5/6 rounded-sm bg-surface-container-high" />
      </div>
    </div>
  );
}

interface PanelErrorProps {
  message: string;
  onRetry: () => void;
}

export function WorkspacePanelError({ message, onRetry }: PanelErrorProps) {
  return (
    <div className="p-gutter-lg" role="alert">
      <p className="text-title-md">Bagian ini tidak dapat dimuat</p>
      <p className="mt-1 text-body-md text-on-surface-variant">{message}</p>
      <button
        className="mt-gutter-md inline-flex items-center gap-2 rounded-full border border-outline px-4 py-2 text-label-lg transition-colors duration-100 ease-out hover:bg-surface-container-low"
        onClick={onRetry}
        type="button"
      >
        Coba lagi
      </button>
    </div>
  );
}

interface PanelEmptyProps {
  message: string;
}

export function WorkspacePanelEmpty({ message }: PanelEmptyProps) {
  return (
    <div className="p-gutter-lg">
      <p className="text-body-md text-on-surface-variant">{message}</p>
    </div>
  );
}

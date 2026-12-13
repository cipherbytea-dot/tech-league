import { IconChevronRight } from "@/components/icons";

interface HomeLoadErrorProps {
  message: string;
  onRetry: () => void;
}

export function HomeLoadError({ message, onRetry }: HomeLoadErrorProps) {
  return (
    <div className="card-surface p-gutter-lg">
      <p className="text-title-md">Daftar proyek tidak dapat dimuat</p>
      <p className="mt-1 text-body-md text-on-surface-variant">{message}</p>
      <button
        className="mt-gutter-md inline-flex items-center gap-2 rounded-full border border-outline px-4 py-2 text-label-lg transition-colors duration-100 ease-out hover:bg-surface-container-low"
        onClick={onRetry}
        type="button"
      >
        Coba lagi
        <IconChevronRight className="size-4" />
      </button>
    </div>
  );
}

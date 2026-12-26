import { IconArrowLeft, IconArrowRight } from "@/components/icons";

interface PaginationProps {
  page: number;
  pageCount: number;
  start: number;
  end: number;
  total: number;
  onPageChange: (page: number) => void;
  label?: string;
}

const STEP_CLASSES =
  "inline-flex items-center gap-1.5 rounded-full border border-outline-variant bg-surface-container-lowest px-3 py-1.5 text-label-md text-primary transition-colors duration-100 ease-out hover:bg-surface-container-low disabled:cursor-not-allowed disabled:opacity-40";

const PAGE_CLASSES =
  "inline-flex h-8 min-w-[32px] items-center justify-center rounded-full border px-2 font-mono text-mono-sm tabular-nums transition-colors duration-100 ease-out";

export function Pagination({
  page,
  pageCount,
  start,
  end,
  total,
  onPageChange,
  label = "Paginasi daftar",
}: PaginationProps) {
  if (pageCount <= 1) {
    return null;
  }
  const pages = Array.from({ length: pageCount }, (_, index) => index + 1);

  return (
    <nav
      aria-label={label}
      className="mt-gutter-md flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between"
      role="navigation"
    >
      <p className="font-mono text-mono-sm tabular-nums text-on-surface-variant">
        Menampilkan {start}–{end} dari {total}
      </p>
      <div className="flex flex-wrap items-center gap-1">
        <button
          className={STEP_CLASSES}
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
          type="button"
        >
          <IconArrowLeft className="size-3.5" />
          Sebelumnya
        </button>
        {pages.map((item) => {
          const active = item === page;
          return (
            <button
              aria-current={active ? "page" : undefined}
              aria-label={`Halaman ${item}`}
              className={`${PAGE_CLASSES} ${
                active
                  ? "border-primary bg-primary text-on-primary"
                  : "border-outline-variant bg-surface-container-lowest text-on-surface-variant hover:bg-surface-container-low"
              }`}
              key={item}
              onClick={() => onPageChange(item)}
              type="button"
            >
              {item}
            </button>
          );
        })}
        <button
          className={STEP_CLASSES}
          disabled={page >= pageCount}
          onClick={() => onPageChange(page + 1)}
          type="button"
        >
          Berikutnya
          <IconArrowRight className="size-3.5" />
        </button>
      </div>
    </nav>
  );
}

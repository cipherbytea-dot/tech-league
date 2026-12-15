import type { ReplacementSuggestion } from "@/lib/workspace/model";
import { sourceName } from "@/lib/workspace/references";

interface ReplacementSuggestionCardProps {
  replacement: ReplacementSuggestion;
  chosen: boolean;
  onChoose: () => void;
}

export function ReplacementSuggestionCard({
  replacement,
  chosen,
  onChoose,
}: ReplacementSuggestionCardProps) {
  const doi = replacement.doi ? ` · DOI ${replacement.doi}` : "";

  return (
    <section className="mt-gutter-lg">
      <h3 className="text-label-md text-on-surface">
        Saran Rujukan Pengganti (Terverifikasi Aktif)
      </h3>
      <div className="mt-gutter-sm flex flex-col gap-gutter-sm rounded-md border border-outline-variant bg-surface-container-low px-gutter-md py-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="min-w-0">
          <p className="text-label-sm text-on-surface">{replacement.title}</p>
          <p className="mt-1 text-body-sm text-success">
            Terverifikasi di {sourceName(replacement.verifiedVia)}
            {doi}
          </p>
        </div>
        <button
          className="shrink-0 self-start rounded-sm border border-outline-variant bg-surface-container-lowest px-3 py-1 text-label-sm text-on-surface transition-colors duration-100 ease-out hover:bg-surface-container-low disabled:cursor-not-allowed disabled:text-on-surface-variant sm:self-auto"
          disabled={chosen}
          onClick={onChoose}
          type="button"
        >
          {chosen ? "Dipilih" : "Pilih"}
        </button>
      </div>
    </section>
  );
}

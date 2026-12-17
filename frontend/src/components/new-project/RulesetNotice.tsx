"use client";

import { IconAlertCircle, IconDocument, IconRefresh } from "@/components/icons";
import type { UseCreateProjectFormResult } from "@/lib/new-project/useCreateProjectForm";

interface RulesetNoticeProps {
  form: UseCreateProjectFormResult;
}

const PANEL_CLASS =
  "flex gap-gutter-md rounded-md border border-outline-variant bg-surface-container-low p-gutter-md";

export function RulesetNotice({ form }: RulesetNoticeProps) {
  const { loadingRulesets, reloadRulesets, ruleset, rulesetError } = form;

  if (loadingRulesets) {
    return (
      <p className="rounded-md border border-outline-variant bg-surface-container-low p-gutter-md text-body-sm text-on-surface-variant">
        Memuat pustaka aturan…
      </p>
    );
  }

  if (rulesetError) {
    return (
      <div className={`${PANEL_CLASS} border-error-container`} role="alert">
        <IconAlertCircle className="mt-0.5 size-5 shrink-0 text-error" />
        <div>
          <p className="text-body-md text-on-surface">{rulesetError}</p>
          <button
            className="mt-2 inline-flex items-center gap-1.5 text-label-md text-primary underline decoration-outline-variant underline-offset-4 hover:decoration-primary"
            onClick={reloadRulesets}
            type="button"
          >
            <IconRefresh className="size-4" />
            Coba lagi
          </button>
        </div>
      </div>
    );
  }

  if (!ruleset) {
    return (
      <div className={PANEL_CLASS}>
        <IconAlertCircle className="mt-0.5 size-5 shrink-0 text-warning" />
        <p className="text-body-md text-on-surface">
          Aturan untuk skema ini belum tersimpan. Unggah panduan proposal agar
          Telisik menyusunnya.
        </p>
      </div>
    );
  }

  return (
    <div className={PANEL_CLASS}>
      <IconDocument className="mt-0.5 size-5 shrink-0 text-primary" />
      <div className="min-w-0">
        <p className="text-body-md text-on-surface">
          Aturan untuk <strong className="font-bold">{ruleset.name}</strong>{" "}
          sudah tersimpan. Telisik akan langsung memakainya tanpa perlu membaca
          ulang panduan dari awal.
        </p>
        {ruleset.deadline_label ? (
          <p className="mt-2 font-mono text-mono-sm text-on-surface-variant">
            Tenggat skema: {ruleset.deadline_label}
          </p>
        ) : (
          <p className="mt-2 text-body-sm text-error">
            Tenggat skema belum tersedia di pustaka aturan.
          </p>
        )}
      </div>
    </div>
  );
}

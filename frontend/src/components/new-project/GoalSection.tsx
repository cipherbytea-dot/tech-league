"use client";

import { NewProjectSection } from "@/components/new-project/NewProjectSection";
import { INPUT_CLASS } from "@/components/new-project/fieldStyles";
import { MAX_GOAL_CHARS } from "@/lib/new-project/constants";
import type { UseCreateProjectFormResult } from "@/lib/new-project/useCreateProjectForm";

interface GoalSectionProps {
  form: UseCreateProjectFormResult;
}

const SAMPLE_GOAL =
  "Periksa proposal saya terhadap panduan ini. Pastikan semua pustaka saya nyata dan masih valid. Saya mau kirim lusa.";

export function GoalSection({ form }: GoalSectionProps) {
  const { errors, setField, values } = form;

  return (
    <NewProjectSection
      description="Tulis dengan bahasa sehari-hari. Agen akan menyusun langkah pemeriksaan sesuai permintaan Anda."
      step={3}
      title="Apa yang Ingin Diperiksa?"
    >
      <label className="block text-label-md text-on-surface" htmlFor="project-goal">
        Tujuan Pemeriksaan
      </label>
      <textarea
        aria-describedby={errors.goal ? "project-goal-error" : undefined}
        aria-invalid={Boolean(errors.goal)}
        className={`mt-1.5 min-h-[104px] resize-y ${INPUT_CLASS} ${
          errors.goal ? "border-error focus:border-error" : ""
        }`}
        id="project-goal"
        maxLength={MAX_GOAL_CHARS}
        onChange={(event) => setField("goal", event.target.value)}
        placeholder={SAMPLE_GOAL}
        value={values.goal}
      />
      <div className="mt-1.5 flex items-start justify-between gap-gutter-sm">
        {errors.goal ? (
          <p className="text-body-sm text-error" id="project-goal-error">
            {errors.goal}
          </p>
        ) : (
          <span />
        )}
        <span className="shrink-0 font-mono text-mono-sm tabular-nums text-on-surface-variant">
          {values.goal.trim().length}/{MAX_GOAL_CHARS}
        </span>
      </div>
    </NewProjectSection>
  );
}

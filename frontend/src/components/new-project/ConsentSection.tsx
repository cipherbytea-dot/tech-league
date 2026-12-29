"use client";

import Link from "next/link";

import { IconAlertCircle } from "@/components/icons";
import { PrivacyDialog } from "@/components/layout/PrivacyDialog";
import { NewProjectSection } from "@/components/new-project/NewProjectSection";
import { APP_HOME_PATH } from "@/lib/auth/guards";
import type { UseCreateProjectFormResult } from "@/lib/new-project/useCreateProjectForm";

interface ConsentSectionProps {
  form: UseCreateProjectFormResult;
}

export function ConsentSection({ form }: ConsentSectionProps) {
  const { canSubmit, errors, setField, submitError, submitting, values } = form;

  return (
    <NewProjectSection
      description="Berkas Anda diproses hanya untuk pemeriksaan ini dan dihapus otomatis setelah 7 hari."
      step={4}
      title="Persetujuan Data"
    >
      <div className="rounded-md border border-outline-variant bg-surface-container-low p-gutter-md">
        <div className="flex items-start gap-3">
          <input
            aria-describedby={errors.consent ? "project-consent-error" : undefined}
            aria-invalid={Boolean(errors.consent)}
            aria-label="Saya menyetujui berkas proposal ini diproses oleh Telisik untuk pemeriksaan format dan daftar pustaka, dan saya sudah membaca Kebijakan Privasi."
            checked={values.consent}
            className="mt-1 size-4 shrink-0 accent-primary"
            id="project-consent"
            onChange={(event) => setField("consent", event.target.checked)}
            type="checkbox"
          />
          <div className="text-body-md text-on-surface">
            <label htmlFor="project-consent">
              Saya menyetujui berkas proposal ini diproses oleh Telisik untuk
              pemeriksaan format dan daftar pustaka, dan saya sudah membaca{" "}
            </label>
            <PrivacyDialog
              className="font-bold text-primary underline decoration-outline-variant underline-offset-2 hover:decoration-primary"
              label="Kebijakan Privasi"
            />
            <span>.</span>
            {errors.consent ? (
              <p
                className="mt-2 text-body-sm text-error"
                id="project-consent-error"
              >
                {errors.consent}
              </p>
            ) : null}
          </div>
        </div>
      </div>

      {errors.form ? (
        <p className="mt-gutter-md flex gap-2 text-body-sm text-error" role="alert">
          <IconAlertCircle className="mt-0.5 size-4 shrink-0" />
          {errors.form}
        </p>
      ) : null}

      {submitError ? (
        <p
          className="mt-gutter-md flex gap-2 rounded-md border border-error-container bg-error-container/40 p-gutter-md text-body-md text-on-error-container"
          role="alert"
        >
          <IconAlertCircle className="mt-0.5 size-4 shrink-0" />
          {submitError}
        </p>
      ) : null}

      <div className="mt-gutter-lg flex flex-wrap items-center justify-between gap-gutter-md border-t border-outline-variant pt-gutter-lg">
        <p className="text-body-sm text-on-surface-variant">
          Centang persetujuan di atas untuk mulai memeriksa.
        </p>
        <div className="flex items-center gap-gutter-sm">
          <Link
            className="rounded-full border border-outline px-6 py-2 text-label-lg text-on-surface transition-colors duration-100 ease-out hover:bg-surface-container-low"
            href={APP_HOME_PATH}
          >
            Batal
          </Link>
          <button
            className={[
              "inline-flex items-center gap-2 rounded-full px-6 py-2 text-label-lg transition-colors duration-100 ease-out",
              canSubmit
                ? "bg-primary text-on-primary hover:bg-primary-container"
                : "cursor-not-allowed bg-surface-container-high text-on-surface-variant",
            ].join(" ")}
            disabled={!canSubmit}
            type="submit"
          >
            {submitting ? "Memulai…" : "Mulai Pemeriksaan"}
          </button>
        </div>
      </div>
    </NewProjectSection>
  );
}

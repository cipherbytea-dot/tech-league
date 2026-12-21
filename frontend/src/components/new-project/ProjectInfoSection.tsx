"use client";

import {
  IconAlertCircle,
  IconChevronRight,
} from "@/components/icons";
import {
  CITATION_STYLE_OPTIONS,
  PROPOSAL_TYPE_OPTIONS,
} from "@/lib/new-project/constants";
import type { UseCreateProjectFormResult } from "@/lib/new-project/useCreateProjectForm";
import { NewProjectSection } from "@/components/new-project/NewProjectSection";
import { RulesetNotice } from "@/components/new-project/RulesetNotice";
import {
  INPUT_CLASS,
  INPUT_INVALID_CLASS,
  LABEL_CLASS,
  SELECT_CLASS,
} from "@/components/new-project/fieldStyles";

interface ProjectInfoSectionProps {
  form: UseCreateProjectFormResult;
}

const SELECT_ICON_CLASS =
  "pointer-events-none absolute right-3 top-1/2 size-4 -translate-y-1/2 rotate-90 text-on-surface-variant";

export function ProjectInfoSection({ form }: ProjectInfoSectionProps) {
  const { allowedProposalTypes: allowedTypes, errors, rulesets, setField, values } = form;
  const typeOptions =
    allowedTypes.length > 0
      ? PROPOSAL_TYPE_OPTIONS.filter((option) =>
          allowedTypes.includes(option.value),
        )
      : PROPOSAL_TYPE_OPTIONS;

  return (
    <NewProjectSection
      description="Satu proyek digunakan untuk memeriksa satu skema proposal berbahasa Indonesia."
      step={1}
      title="Info Proposal"
    >
      <div className="space-y-gutter-md">
        <div>
          <label className={LABEL_CLASS} htmlFor="project-title">
            Nama Proyek / Judul Proposal
          </label>
          <input
            aria-describedby={errors.title ? "project-title-error" : undefined}
            aria-invalid={Boolean(errors.title)}
            className={`mt-1.5 ${INPUT_CLASS} ${
              errors.title ? INPUT_INVALID_CLASS : ""
            }`}
            id="project-title"
            onChange={(event) => setField("title", event.target.value)}
            placeholder="Sistem Peringatan Dini Kekeringan Lahan Sawah Berbasis Citra Terbuka"
            value={values.title}
          />
          {errors.title ? (
            <p className="mt-1 text-body-sm text-error" id="project-title-error">
              {errors.title}
            </p>
          ) : null}
        </div>

        <div>
          <label className={LABEL_CLASS} htmlFor="project-proposal-type">
            Jenis Proposal
          </label>
          <div className="relative mt-1.5">
            <select
              className={SELECT_CLASS}
              id="project-proposal-type"
              onChange={(event) =>
                setField(
                  "proposalType",
                  event.target.value as typeof values.proposalType,
                )
              }
              value={values.proposalType}
            >
              {typeOptions.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
            <IconChevronRight className={SELECT_ICON_CLASS} />
          </div>
        </div>

        <div className="grid gap-gutter-md sm:grid-cols-2">
          <div>
            <label className={LABEL_CLASS} htmlFor="project-scheme">
              Skema Proposal
            </label>
            <div className="relative mt-1.5">
              <select
                className={`${SELECT_CLASS} ${
                  errors.schemeCode ? INPUT_INVALID_CLASS : ""
                }`}
                id="project-scheme"
                onChange={(event) => {
                  const schemeCode = event.target.value;
                  setField("schemeCode", schemeCode);
                  // Skema menentukan jenis proposal; samakan agar tidak ditolak backend.
                  const selected = rulesets.find(
                    (item) => item.scheme_code === schemeCode,
                  );
                  if (selected?.proposal_type) {
                    setField("proposalType", selected.proposal_type);
                  }
                }}
                value={values.schemeCode}
              >
                {rulesets.map((item) => (
                  <option key={item.id} value={item.scheme_code}>
                    {item.name}
                  </option>
                ))}
              </select>
              <IconChevronRight className={SELECT_ICON_CLASS} />
            </div>
            {errors.schemeCode ? (
              <p className="mt-1 text-body-sm text-error">
                <IconAlertCircle className="mr-1 inline size-3.5 align-[-2px]" />
                {errors.schemeCode}
              </p>
            ) : null}
          </div>
          <div>
            <label className={LABEL_CLASS} htmlFor="project-citation">
              Gaya Penulisan Pustaka
            </label>
            <div className="relative mt-1.5">
              <select
                className={SELECT_CLASS}
                id="project-citation"
                onChange={(event) =>
                  setField(
                    "citationStyle",
                    event.target.value as typeof values.citationStyle,
                  )
                }
                value={values.citationStyle}
              >
                {CITATION_STYLE_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
              <IconChevronRight className={SELECT_ICON_CLASS} />
            </div>
          </div>
        </div>

        <RulesetNotice form={form} />
      </div>
    </NewProjectSection>
  );
}

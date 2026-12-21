"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";

import { ApiError } from "@/lib/api/client";
import { uploadDocument } from "@/lib/api/documents";
import { createProject, getRulesets, postConsent } from "@/lib/api/projects";
import { startRun } from "@/lib/api/runs";
import type { ProposalType, RulesetSummary } from "@/lib/api/types";
import { resolveDemoMode } from "@/lib/auth/guards";
import { isTokenValid } from "@/lib/auth/token";
import {
  createDemoClient,
  createDemoIdempotencyKey,
  DEMO_RULESETS,
} from "@/lib/new-project/demo";
import {
  availableProposalTypes,
  resolveSchemeCode,
  schemesForProposalType,
} from "@/lib/new-project/proposalTypes";
import {
  describeApiError,
  type NewProjectClient,
  type NewProjectForm,
  SubmitStepError,
  submitNewProject,
} from "@/lib/new-project/submit";
import {
  validateNewProject,
  type NewProjectErrors,
  type NewProjectField,
} from "@/lib/new-project/validation";

const LIVE_CLIENT: NewProjectClient = {
  createProject,
  postConsent,
  startRun,
  uploadDocument,
};

const DEMO_CLIENT = createDemoClient();
const makeDemoKey = createDemoIdempotencyKey();

const INITIAL_VALUES: NewProjectForm = {
  citationStyle: "apa",
  consent: false,
  draftFile: null,
  goal: "",
  guideFile: null,
  proposalType: "penelitian",
  schemeCode: "",
  title: "",
};

export interface UseCreateProjectFormResult {
  values: NewProjectForm;
  rulesets: RulesetSummary[];
  /** Skema yang tersedia untuk jenis proposal terpilih. */
  schemes: RulesetSummary[];
  /** Jenis yang punya minimal satu skema; kosong saat aturan belum dimuat. */
  availableProposalTypes: ProposalType[];
  ruleset: RulesetSummary | null;
  loadingRulesets: boolean;
  rulesetError: string | null;
  errors: NewProjectErrors;
  submitting: boolean;
  submitError: string | null;
  canSubmit: boolean;
  setField: <K extends keyof NewProjectForm>(
    field: K,
    value: NewProjectForm[K],
  ) => void;
  reloadRulesets: () => void;
  submit: () => Promise<void>;
}

function withoutFieldError(
  errors: NewProjectErrors,
  field: NewProjectField,
): NewProjectErrors {
  if (!errors[field]) {
    return errors;
  }
  const next = { ...errors };
  delete next[field];
  return next;
}

export function useCreateProjectForm(
  demo: boolean,
): UseCreateProjectFormResult {
  const router = useRouter();
  // Sesi valid selalu memakai backend nyata; klien demo hanya untuk pengunjung
  // tanpa sesi agar proyek yang dibuat benar-benar ada di server.
  const effectiveDemo = resolveDemoMode(demo, isTokenValid());
  const [values, setValues] = useState<NewProjectForm>(INITIAL_VALUES);
  const [rulesets, setRulesets] = useState<RulesetSummary[]>(
    effectiveDemo ? DEMO_RULESETS : [],
  );
  const [loadingRulesets, setLoadingRulesets] = useState(!effectiveDemo);
  const [rulesetError, setRulesetError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [errors, setErrors] = useState<NewProjectErrors>({});
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [createdProjectId, setCreatedProjectId] = useState<string | null>(null);

  useEffect(() => {
    if (effectiveDemo) {
      return;
    }

    let cancelled = false;
    async function load() {
      try {
        const response = await getRulesets();
        if (!cancelled) {
          setRulesets(response.items);
          setRulesetError(null);
        }
      } catch (cause) {
        if (!cancelled) {
          setRulesetError(
            cause instanceof ApiError
              ? cause.message
              : "Pustaka aturan gagal dimuat. Periksa koneksi lalu coba lagi.",
          );
        }
      } finally {
        if (!cancelled) {
          setLoadingRulesets(false);
        }
      }
    }

    void load();
    return () => {
      cancelled = true;
    };
  }, [effectiveDemo, reloadKey]);

  const setField = useCallback(
    <K extends keyof NewProjectForm>(field: K, value: NewProjectForm[K]) => {
      setValues((current) => ({ ...current, [field]: value }));
      setErrors((current) =>
        withoutFieldError(current, field as NewProjectField),
      );
    },
    [],
  );

  const reloadRulesets = useCallback(() => {
    setLoadingRulesets(true);
    setReloadKey((key) => key + 1);
  }, []);

  const currentValues = useMemo<NewProjectForm>(() => {
    const schemes = schemesForProposalType(rulesets, values.proposalType);
    const schemeCode = resolveSchemeCode(values.schemeCode, schemes);
    if (schemeCode === values.schemeCode) {
      return values;
    }
    return { ...values, schemeCode };
  }, [rulesets, values]);

  const schemes = useMemo(
    () => schemesForProposalType(rulesets, currentValues.proposalType),
    [currentValues.proposalType, rulesets],
  );

  const availableTypes = useMemo(
    () => availableProposalTypes(rulesets),
    [rulesets],
  );

  const ruleset = useMemo(
    () =>
      schemes.find((item) => item.scheme_code === currentValues.schemeCode) ??
      null,
    [currentValues.schemeCode, schemes],
  );

  const canSubmit = useMemo(
    () =>
      Boolean(currentValues.draftFile) &&
      currentValues.consent &&
      currentValues.title.trim().length > 0 &&
      currentValues.goal.trim().length > 0 &&
      Boolean(ruleset?.deadline_at) &&
      !submitting,
    [currentValues, ruleset, submitting],
  );

  const submit = useCallback(async () => {
    if (!ruleset) {
      setErrors({
        schemeCode:
          schemes.length === 0
            ? "Belum ada skema untuk jenis proposal ini."
            : "Pilih skema proposal.",
      });
      return;
    }

    const result = validateNewProject(currentValues, ruleset);
    setErrors(result.errors);
    if (!result.valid) {
      return;
    }

    setSubmitting(true);
    setSubmitError(null);
    try {
      const outcome = await submitNewProject(
        currentValues,
        ruleset,
        {
          client: effectiveDemo ? DEMO_CLIENT : LIVE_CLIENT,
          makeIdempotencyKey: effectiveDemo
            ? makeDemoKey
            : () => crypto.randomUUID(),
          onProjectCreated: setCreatedProjectId,
        },
        createdProjectId,
      );
      router.push(
        `/projects/${outcome.projectId}/ruang-kerja?run=${outcome.runId}`,
      );
    } catch (error) {
      setSubmitError(
        error instanceof SubmitStepError
          ? error.message
          : describeApiError(error, "project"),
      );
    } finally {
      setSubmitting(false);
    }
  }, [createdProjectId, currentValues, effectiveDemo, router, ruleset, schemes.length]);

  return {
    availableProposalTypes: availableTypes,
    canSubmit,
    errors,
    loadingRulesets,
    reloadRulesets,
    ruleset,
    rulesetError,
    rulesets,
    schemes,
    setField,
    submit,
    submitError,
    submitting,
    values: currentValues,
  };
}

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
  allowedProposalTypes,
  resolveProposalType,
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
  ruleset: RulesetSummary | null;
  allowedProposalTypes: ProposalType[];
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
    const fallback = rulesets[0]?.scheme_code ?? "";
    const withScheme =
      values.schemeCode || !fallback
        ? values
        : { ...values, schemeCode: fallback };
    // Skema bisa terisi otomatis atau berubah; jenis proposal wajib mengikuti
    // jenis yang tersedia agar backend tidak menolak RULESET_TYPE_MISMATCH.
    const allowed = allowedProposalTypes(rulesets, withScheme.schemeCode);
    const proposalType = resolveProposalType(
      withScheme.proposalType,
      allowed,
    );
    return proposalType === withScheme.proposalType
      ? withScheme
      : { ...withScheme, proposalType };
  }, [rulesets, values]);

  const ruleset = useMemo(
    () =>
      rulesets.find(
        (item) => item.scheme_code === currentValues.schemeCode,
      ) ?? null,
    [currentValues.schemeCode, rulesets],
  );

  const allowedTypes = useMemo(
    () => allowedProposalTypes(rulesets, currentValues.schemeCode),
    [rulesets, currentValues.schemeCode],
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
      setErrors({ schemeCode: "Pilih skema proposal." });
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
  }, [createdProjectId, currentValues, effectiveDemo, router, ruleset]);

  return {
    allowedProposalTypes: allowedTypes,
    canSubmit,
    errors,
    loadingRulesets,
    reloadRulesets,
    ruleset,
    rulesetError,
    rulesets,
    setField,
    submit,
    submitError,
    submitting,
    values: currentValues,
  };
}

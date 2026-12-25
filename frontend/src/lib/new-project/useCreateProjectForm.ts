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
  rulesetsForProposalType,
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
  consent: false,
  draftFile: null,
  goal: "",
  guideFile: null,
  proposalType: "penelitian",
  title: "",
};

export interface UseCreateProjectFormResult {
  values: NewProjectForm;
  rulesets: RulesetSummary[];
  /** Jenis yang punya minimal satu aturan; kosong saat aturan belum dimuat. */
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

  const availableTypes = useMemo(
    () => availableProposalTypes(rulesets),
    [rulesets],
  );

  const ruleset = useMemo(
    () => rulesetsForProposalType(rulesets, values.proposalType)[0] ?? null,
    [rulesets, values.proposalType],
  );

  const canSubmit = useMemo(
    () =>
      Boolean(values.draftFile) &&
      values.consent &&
      values.title.trim().length > 0 &&
      values.goal.trim().length > 0 &&
      Boolean(ruleset) &&
      !submitting,
    [ruleset, submitting, values],
  );

  const submit = useCallback(async () => {
    if (!ruleset) {
      setErrors({
        form: "Belum ada pustaka aturan untuk jenis proposal ini. Muat ulang pustaka aturan atau pilih jenis lain.",
      });
      return;
    }

    const result = validateNewProject(values);
    setErrors(result.errors);
    if (!result.valid) {
      return;
    }

    setSubmitting(true);
    setSubmitError(null);
    try {
      const outcome = await submitNewProject(
        values,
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
  }, [createdProjectId, effectiveDemo, router, ruleset, values]);

  return {
    availableProposalTypes: availableTypes,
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
    values,
  };
}

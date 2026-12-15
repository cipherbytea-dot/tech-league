"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { getRunApprovals } from "@/lib/api/approvals";
import { ApiError } from "@/lib/api/client";
import { listRunFindings } from "@/lib/api/findings";
import {
  getReferenceSummary,
  listReferenceAttempts,
  listReferences,
  reverifyReference,
} from "@/lib/api/references";
import type {
  ProjectDetail,
  ReferenceCounts,
  Run,
  RunEvent,
  VerificationAttempt,
} from "@/lib/api/types";
import type { StatusTone } from "@/lib/tracking/labels";

import { buildAgentSteps, draftFormatFromProject } from "./agent";
import {
  DEMO_AGENT_STEPS,
  DEMO_ATTEMPTS_BY_REFERENCE,
  DEMO_FINDINGS,
  DEMO_MEASUREMENT_SUMMARY,
  DEMO_OUTAGE_ATTEMPTS,
  DEMO_REFERENCE_COUNTS,
  DEMO_REFERENCE_VIEWS,
} from "./demo";
import {
  fromApprovalFinding,
  fromFinding,
  groupFindings,
  summarizeFindings,
} from "./findings";
import { measurementSummaryFromEvents } from "./measurements";
import type {
  FindingGroups,
  FindingSource,
  FindingView,
  MeasurementSummary,
  ReferenceView,
  SourceOutage,
  SourceTraceChip,
  TriageSummary,
  WorkspaceAgentStep,
  WorkspaceScenario,
  WorkspaceTab,
} from "./model";
import { deriveSourceOutage } from "./outages";
import {
  buildSourceTrace,
  countsFromViews,
  orderReferenceViewsForReview,
  referenceListFooter,
  referenceViewsFromReferences,
} from "./references";
import {
  normalizeRevisionNote,
  revisionSavedNotice,
  saveMarkedRevision,
  type MarkedRevision,
  type MarkedRevisionInput,
} from "./revision";
import { DEMO_PROJECT } from "@/lib/tracking/demo";

const FINDINGS_LIMIT = 100;
const REFERENCES_LIMIT = 100;
const ATTEMPTS_LIMIT = 100;
const MAX_ATTEMPT_REFERENCES = 20;
const VISIBLE_REFERENCE_LIMIT = 5;
const EMPTY_ATTEMPTS: VerificationAttempt[] = [];

export const LIVE_FINDINGS_FALLBACK_NOTICE =
  "Rincian temuan lengkap belum tersedia dari server; menampilkan ringkasan dari daftar persetujuan tanpa halaman bukti dan label keyakinan.";

export interface WorkspaceNotice {
  message: string;
  tone: StatusTone;
}

interface UseAuditWorkspaceOptions {
  mode: "demo" | "live";
  projectId: string;
  runId: string | null;
  project: ProjectDetail | null;
  run: Run | null;
  events: RunEvent[];
  scenario: WorkspaceScenario;
  initialTab: WorkspaceTab;
}

export interface AuditWorkspaceController {
  project: ProjectDetail | null;
  findings: FindingView[];
  findingGroups: FindingGroups;
  triage: TriageSummary;
  findingsSource: FindingSource | null;
  findingsNotice: string | null;
  findingsError: string | null;
  findingsLoading: boolean;
  steps: WorkspaceAgentStep[];
  references: ReferenceView[];
  visibleReferences: ReferenceView[];
  referenceCounts: ReferenceCounts;
  referenceFooter: string;
  referencesError: string | null;
  referencesLoading: boolean;
  selectedFinding: FindingView | null;
  selectedReference: ReferenceView | null;
  selectedReferenceChips: SourceTraceChip[];
  selectedReferenceChosen: boolean;
  attemptsLoading: boolean;
  measurements: MeasurementSummary;
  outage: SourceOutage | null;
  showOutage: boolean;
  tab: WorkspaceTab;
  setTab: (tab: WorkspaceTab) => void;
  selectFinding: (id: string) => void;
  selectReference: (id: string) => void;
  chooseReplacement: (referenceId: string) => void;
  markedRevisions: Record<string, MarkedRevision>;
  saveRevision: (input: MarkedRevisionInput) => void;
  notice: WorkspaceNotice | null;
  clearNotice: () => void;
  reverifying: boolean;
  reverify: () => Promise<void>;
  dismissOutage: () => void;
  retry: () => void;
}

function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof ApiError) {
    return error.message;
  }
  if (error instanceof TypeError) {
    return "Tidak dapat menghubungi server. Periksa koneksi lalu coba lagi.";
  }
  return fallback;
}

async function loadLiveFindings(runId: string): Promise<{
  items: FindingView[];
  source: FindingSource;
  notice: string | null;
}> {
  try {
    const page = await listRunFindings({ limit: FINDINGS_LIMIT, runId });
    return {
      items: page.items.map(fromFinding),
      notice: null,
      source: "findings",
    };
  } catch (error) {
    if (!(error instanceof ApiError) || (error.status !== 404 && error.status !== 405)) {
      throw error;
    }
    const approvals = await getRunApprovals(runId);
    return {
      items: approvals.findings.map(fromApprovalFinding),
      notice: LIVE_FINDINGS_FALLBACK_NOTICE,
      source: "approvals",
    };
  }
}

async function loadLiveReferences(projectId: string): Promise<{
  views: ReferenceView[];
  counts: ReferenceCounts;
}> {
  const [page, summary] = await Promise.all([
    listReferences(projectId, { limit: REFERENCES_LIMIT }),
    getReferenceSummary(projectId).catch(() => null),
  ]);
  const views = orderReferenceViewsForReview(
    referenceViewsFromReferences(page.items),
  );
  return { counts: summary ?? countsFromViews(views), views };
}

function draftFormatOf(project: ProjectDetail | null): "docx" | "pdf" | null {
  const draft = project?.documents.find((document) => document.kind === "draft");
  return draftFormatFromProject(draft);
}

export function useAuditWorkspace({
  mode,
  projectId,
  runId,
  project,
  run,
  events,
  scenario,
  initialTab,
}: UseAuditWorkspaceOptions): AuditWorkspaceController {
  const isDemo = mode === "demo";
  const [tab, setTabState] = useState<WorkspaceTab>(initialTab);
  const [selectedFindingId, setSelectedFindingId] = useState<string | null>(null);
  const [selectedReferenceId, setSelectedReferenceId] = useState<string | null>(null);
  const [findings, setFindings] = useState<FindingView[]>(
    isDemo ? DEMO_FINDINGS : [],
  );
  const [findingsSource, setFindingsSource] = useState<FindingSource | null>(
    isDemo ? "findings" : null,
  );
  const [findingsNotice, setFindingsNotice] = useState<string | null>(null);
  const [findingsError, setFindingsError] = useState<string | null>(null);
  const [findingsLoading, setFindingsLoading] = useState(!isDemo);
  const [references, setReferences] = useState<ReferenceView[]>(
    isDemo ? orderReferenceViewsForReview(DEMO_REFERENCE_VIEWS) : [],
  );
  const [referenceCounts, setReferenceCounts] = useState<ReferenceCounts>(
    isDemo ? DEMO_REFERENCE_COUNTS : { problem: 0, review: 0, total: 0, verified: 0 },
  );
  const [referencesError, setReferencesError] = useState<string | null>(null);
  const [referencesLoading, setReferencesLoading] = useState(!isDemo);
  const [attemptsByReference, setAttemptsByReference] = useState<
    Record<string, VerificationAttempt[]>
  >(isDemo ? DEMO_ATTEMPTS_BY_REFERENCE : {});
  const [markedRevisions, setMarkedRevisions] = useState<
    Record<string, MarkedRevision>
  >({});
  const [chosenReplacements, setChosenReplacements] = useState<
    Record<string, boolean>
  >({});
  const [notice, setNotice] = useState<WorkspaceNotice | null>(null);
  const [reverifying, setReverifying] = useState(false);
  const [outageDismissed, setOutageDismissed] = useState(false);
  const [reloadToken, setReloadToken] = useState(0);
  const requestedAttemptsRef = useRef<Set<string>>(new Set());

  useEffect(() => {
    if (isDemo || !runId) {
      return;
    }
    const activeRunId = runId;
    let cancelled = false;
    async function start() {
      try {
        const result = await loadLiveFindings(activeRunId);
        if (cancelled) {
          return;
        }
        setFindings(result.items);
        setFindingsSource(result.source);
        setFindingsNotice(result.notice);
        setFindingsError(null);
      } catch (error) {
        if (cancelled) {
          return;
        }
        setFindingsError(errorMessage(error, "Temuan tidak dapat dimuat."));
      } finally {
        if (!cancelled) {
          setFindingsLoading(false);
        }
      }
    }
    void start();
    return () => {
      cancelled = true;
    };
  }, [isDemo, reloadToken, runId]);

  useEffect(() => {
    if (isDemo) {
      return;
    }
    let cancelled = false;
    async function start() {
      try {
        const result = await loadLiveReferences(projectId);
        if (cancelled) {
          return;
        }
        setReferences(result.views);
        setReferenceCounts(result.counts);
        setReferencesError(null);
      } catch (error) {
        if (cancelled) {
          return;
        }
        setReferencesError(
          errorMessage(error, "Daftar pustaka tidak dapat dimuat."),
        );
      } finally {
        if (!cancelled) {
          setReferencesLoading(false);
        }
      }
    }
    void start();
    return () => {
      cancelled = true;
    };
  }, [isDemo, projectId, reloadToken]);

  const loadAttemptsFor = useCallback(
    async (ids: string[]) => {
      if (isDemo) {
        return;
      }
      const targets = ids.filter(
        (id) => id && !requestedAttemptsRef.current.has(id),
      );
      if (targets.length === 0) {
        return;
      }
      for (const id of targets) {
        requestedAttemptsRef.current.add(id);
      }
      await Promise.all(
        targets.map(async (id) => {
          let items: VerificationAttempt[] = EMPTY_ATTEMPTS;
          try {
            const page = await listReferenceAttempts(id, { limit: ATTEMPTS_LIMIT });
            items = page.items;
          } catch {
            items = EMPTY_ATTEMPTS;
          }
          setAttemptsByReference((current) => ({ ...current, [id]: items }));
        }),
      );
    },
    [isDemo],
  );

  useEffect(() => {
    if (isDemo || references.length === 0) {
      return;
    }
    const ids = references
      .slice(0, MAX_ATTEMPT_REFERENCES)
      .map((view) => view.reference.id);
    void loadAttemptsFor(ids);
  }, [isDemo, loadAttemptsFor, references]);

  const selectedFinding = useMemo(
    () =>
      findings.find((finding) => finding.id === selectedFindingId) ??
      findings[0] ??
      null,
    [findings, selectedFindingId],
  );
  const selectedReference = useMemo(
    () =>
      references.find((view) => view.reference.id === selectedReferenceId) ??
      references[0] ??
      null,
    [references, selectedReferenceId],
  );
  const selectedReferenceKey = selectedReference?.reference.id ?? null;

  useEffect(() => {
    if (isDemo || !selectedReferenceKey) {
      return;
    }
    void loadAttemptsFor([selectedReferenceKey]);
  }, [isDemo, loadAttemptsFor, selectedReferenceKey]);

  const findingGroups = useMemo(() => groupFindings(findings), [findings]);
  const triage = useMemo(() => summarizeFindings(findings), [findings]);
  const visibleReferences = useMemo(
    () => references.slice(0, VISIBLE_REFERENCE_LIMIT),
    [references],
  );
  const referenceFooter = useMemo(
    () => referenceListFooter(visibleReferences.length, referenceCounts),
    [referenceCounts, visibleReferences.length],
  );

  const selectedReferenceAttempts =
    (selectedReferenceKey
      ? attemptsByReference[selectedReferenceKey]
      : undefined) ?? EMPTY_ATTEMPTS;
  const selectedReferenceChips = useMemo(
    () =>
      selectedReference
        ? buildSourceTrace(selectedReference.reference, selectedReferenceAttempts)
        : [],
    [selectedReference, selectedReferenceAttempts],
  );

  const drafts = useMemo(() => {
    if (isDemo) {
      return DEMO_MEASUREMENT_SUMMARY;
    }
    return measurementSummaryFromEvents(events);
  }, [events, isDemo]);

  const steps = useMemo(() => {
    if (isDemo) {
      return DEMO_AGENT_STEPS;
    }
    return run ? buildAgentSteps(run, draftFormatOf(project)) : [];
  }, [isDemo, project, run]);

  const outage = useMemo<SourceOutage | null>(() => {
    if (isDemo) {
      return scenario === "offline"
        ? deriveSourceOutage(DEMO_OUTAGE_ATTEMPTS)
        : null;
    }
    for (const view of references) {
      const attempts = attemptsByReference[view.reference.id];
      if (!attempts || attempts.length === 0) {
        continue;
      }
      const detected = deriveSourceOutage(attempts);
      if (detected) {
        return detected;
      }
    }
    return null;
  }, [attemptsByReference, isDemo, references, scenario]);

  const setTab = useCallback((next: WorkspaceTab) => {
    setTabState(next);
  }, []);
  const selectFinding = useCallback((id: string) => {
    setSelectedFindingId(id);
  }, []);
  const selectReference = useCallback((id: string) => {
    setSelectedReferenceId(id);
  }, []);
  const clearNotice = useCallback(() => {
    setNotice(null);
  }, []);

  const chooseReplacement = useCallback((referenceId: string) => {
    setChosenReplacements((current) => ({ ...current, [referenceId]: true }));
    setNotice({
      message:
        "Rujukan pengganti dipilih untuk ditinjau. Berkas asli belum diubah dan belum ada yang dikirim.",
      tone: "success",
    });
  }, []);

  const saveRevision = useCallback((input: MarkedRevisionInput) => {
    const revision: MarkedRevision = {
      ...input,
      note: normalizeRevisionNote(input.note),
    };
    setMarkedRevisions((current) => saveMarkedRevision(current, revision));
    setNotice({ message: revisionSavedNotice(revision), tone: "success" });
  }, []);

  const dismissOutage = useCallback(() => {
    setOutageDismissed(true);
    setTabState("temuan");
  }, []);

  const reverify = useCallback(async () => {
    if (reverifying) {
      return;
    }
    setReverifying(true);
    const queuedTotal = references.length;
    const targets = outage
      ? references
      : references.filter((view) => view.reference.status !== "verified");
    try {
      if (isDemo) {
        setNotice({
          message: `Permintaan cek ulang masuk antrean. ${queuedTotal} rujukan menunggu verifikasi ulang.`,
          tone: "warning",
        });
        return;
      }
      if (targets.length === 0) {
        setNotice({ message: "Tidak ada rujukan yang perlu dicek ulang.", tone: "neutral" });
        return;
      }
      const results = await Promise.allSettled(
        targets.map((view) => reverifyReference(view.reference.id)),
      );
      const succeeded = results.filter((result) => result.status === "fulfilled").length;
      if (succeeded === 0) {
        setNotice({
          message: "Permintaan cek ulang gagal dikirim. Coba lagi beberapa saat.",
          tone: "error",
        });
        return;
      }
      const failed = results.length - succeeded;
      const failedNote = failed > 0 ? ` ${failed} rujukan gagal diantrekan.` : "";
      setNotice({
        message: `Permintaan cek ulang masuk antrean. ${succeeded} rujukan menunggu verifikasi ulang.${failedNote}`,
        tone: failed > 0 ? "warning" : "success",
      });
    } catch (error) {
      setNotice({
        message: errorMessage(error, "Permintaan cek ulang gagal dikirim."),
        tone: "error",
      });
    } finally {
      setReverifying(false);
    }
  }, [isDemo, outage, references, reverifying]);

  const retry = useCallback(() => {
    requestedAttemptsRef.current = new Set();
    setFindingsLoading(true);
    setFindingsError(null);
    setFindingsNotice(null);
    setReferencesLoading(true);
    setReferencesError(null);
    setReloadToken((value) => value + 1);
  }, []);

  return {
    attemptsLoading:
      !isDemo &&
      selectedReferenceKey !== null &&
      attemptsByReference[selectedReferenceKey] === undefined,
    chooseReplacement,
    clearNotice,
    dismissOutage,
    findingGroups,
    findings,
    findingsError,
    findingsLoading,
    findingsNotice,
    findingsSource,
    markedRevisions,
    measurements: drafts,
    notice,
    outage,
    project: project ?? (isDemo ? DEMO_PROJECT : null),
    referenceCounts,
    referenceFooter,
    references,
    referencesError,
    referencesLoading,
    reverify,
    reverifying,
    retry,
    saveRevision,
    selectFinding,
    selectReference,
    selectedFinding,
    selectedReference,
    selectedReferenceChips,
    selectedReferenceChosen: selectedReference
      ? Boolean(chosenReplacements[selectedReference.reference.id])
      : false,
    setTab,
    showOutage: outage !== null && !outageDismissed,
    steps,
    tab,
    triage,
    visibleReferences,
  };
}

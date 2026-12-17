import type { ProjectRunItem } from "@/lib/api/types";

export interface VersionProgress {
  run: ProjectRunItem;
  fixedCodes: string[];
  openCodes: string[];
  progressPercent: number;
  fixedFromBaseline: number;
}

function ascendingRuns(runs: ProjectRunItem[]): ProjectRunItem[] {
  return [...runs].sort((left, right) => {
    const byDate = left.created_at.localeCompare(right.created_at);
    return byDate === 0 ? left.id.localeCompare(right.id) : byDate;
  });
}

export function resolveFixedCodes(
  previousCodes: string[],
  currentCodes: string[],
  reportedFixedCodes: string[] = [],
): string[] {
  const current = new Set(currentCodes);
  const fixed = new Set(reportedFixedCodes);
  for (const code of previousCodes) {
    if (!current.has(code)) {
      fixed.add(code);
    }
  }
  return [...fixed].sort();
}

export function buildVersionProgress(
  runs: ProjectRunItem[],
): VersionProgress[] {
  const ordered = ascendingRuns(runs);
  const baseline = new Set(ordered[0]?.finding_codes ?? []);
  let previousCodes: string[] = [];

  return ordered.map((run) => {
    const fixedCodes = resolveFixedCodes(
      previousCodes,
      run.finding_codes,
      run.fixed_codes,
    );
    const current = new Set(run.finding_codes);
    const remaining = baseline.size - [...current].filter((code) => baseline.has(code)).length;
    const progressPercent =
      baseline.size === 0
        ? current.size === 0
          ? 100
          : 0
        : Math.round((remaining / baseline.size) * 100);

    previousCodes = run.finding_codes;
    return {
      fixedCodes,
      fixedFromBaseline: [...baseline].filter((code) => !current.has(code)).length,
      openCodes: run.finding_codes,
      progressPercent: Math.max(0, Math.min(100, progressPercent)),
      run,
    };
  });
}

export function totalFixedCodes(progress: VersionProgress[]): string[] {
  return [
    ...new Set(progress.flatMap((item) => item.fixedCodes)),
  ].sort();
}

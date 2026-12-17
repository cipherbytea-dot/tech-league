import type { HistoryScenario, HistoryView } from "./model";

interface HistoryHrefOptions {
  view?: HistoryView;
  compareKey?: string | null;
}

/** Alamat layar riwayat sambil mempertahankan skenario demo bila ada. */
export function historyHref(
  projectId: string,
  scenario: HistoryScenario | null,
  options: HistoryHrefOptions = {},
): string {
  const query = new URLSearchParams();
  if (scenario) {
    query.set("skenario", scenario);
  }
  if (options.view === "bandingkan") {
    const key = options.compareKey;
    if (key) {
      query.set("bandingkan", key);
    } else {
      query.set("tampilan", "bandingkan");
    }
  }
  if (options.view === "lampiran") {
    query.set("lampiran", "1");
  }
  const suffix = query.size > 0 ? `?${query}` : "";
  return `/projects/${encodeURIComponent(projectId)}/riwayat${suffix}`;
}

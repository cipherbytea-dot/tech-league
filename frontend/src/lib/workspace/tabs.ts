import type { WorkspaceTab } from "./model";

export const WORKSPACE_TAB_ORDER: readonly WorkspaceTab[] = ["temuan", "pustaka"];

export function workspaceTabId(tab: WorkspaceTab): string {
  return `workspace-tab-${tab}`;
}

export function workspacePanelId(tab: WorkspaceTab): string {
  return `workspace-tabpanel-${tab}`;
}

/** Tab tujuan navigasi papan tik, atau null bila tombol bukan navigasi tab. */
export function nextWorkspaceTab(
  current: WorkspaceTab,
  key: string,
): WorkspaceTab | null {
  const total = WORKSPACE_TAB_ORDER.length;
  const index = WORKSPACE_TAB_ORDER.indexOf(current);
  if (key === "ArrowRight") {
    return WORKSPACE_TAB_ORDER[(index + 1) % total] ?? null;
  }
  if (key === "ArrowLeft") {
    return WORKSPACE_TAB_ORDER[(index - 1 + total) % total] ?? null;
  }
  if (key === "Home") {
    return WORKSPACE_TAB_ORDER[0] ?? null;
  }
  if (key === "End") {
    return WORKSPACE_TAB_ORDER[total - 1] ?? null;
  }
  return null;
}

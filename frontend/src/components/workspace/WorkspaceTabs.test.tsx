import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import { WorkspaceTabs } from "./WorkspaceTabs";

function renderTabs(activeTab: "temuan" | "pustaka"): string {
  return renderToStaticMarkup(
    <WorkspaceTabs
      activeTab={activeTab}
      findingCount={3}
      onChange={() => {}}
      referenceCount={5}
    />,
  );
}

test("tab_ruang_kerja_menyertakan_kontrol_panel_dan_roving_tabindex", () => {
  const html = renderTabs("temuan");

  assert.match(html, /role="tablist"/);
  assert.match(
    html,
    /<button[^>]*aria-controls="workspace-tabpanel-temuan"[^>]*aria-selected="true"[^>]*id="workspace-tab-temuan"[^>]*role="tab"[^>]*tabindex="0"[^>]*>Temuan \(3\)<\/button>/,
  );
  assert.match(
    html,
    /<button[^>]*aria-controls="workspace-tabpanel-pustaka"[^>]*aria-selected="false"[^>]*id="workspace-tab-pustaka"[^>]*role="tab"[^>]*tabindex="-1"[^>]*>Daftar Pustaka \(5\)<\/button>/,
  );
});

test("tab_ruang_kerja_memindahkan_tabindex_ke_tab_aktif", () => {
  const html = renderTabs("pustaka");

  assert.match(
    html,
    /<button[^>]*aria-selected="false"[^>]*id="workspace-tab-temuan"[^>]*role="tab"[^>]*tabindex="-1"/,
  );
  assert.match(
    html,
    /<button[^>]*aria-selected="true"[^>]*id="workspace-tab-pustaka"[^>]*role="tab"[^>]*tabindex="0"/,
  );
});

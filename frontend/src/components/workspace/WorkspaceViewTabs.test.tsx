import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import { WorkspaceCard } from "./WorkspaceCard";
import { WorkspaceViewTabs } from "./WorkspaceViewTabs";

const noop = () => {};

test("workspace_view_tabs_menampilkan_dua_tampilan_dan_aktif", () => {
  const html = renderToStaticMarkup(
    <WorkspaceViewTabs activeView="hasil" onChange={noop} />,
  );

  assert.ok(html.includes("Percakapan"));
  assert.ok(html.includes("Hasil"));
  assert.ok(html.includes('id="workspace-view-tab-hasil"'));
  assert.ok(html.includes('aria-controls="workspace-view-panel"'));
  assert.equal(html.match(/aria-selected="true"/g)?.length, 1);
  assert.equal(html.match(/aria-selected="false"/g)?.length, 1);
});

test("workspace_card_membungkus_panel_dengan_tinggi_terbatas", () => {
  const html = renderToStaticMarkup(
    <WorkspaceCard
      activeView="percakapan"
      meta="Siap"
      onViewChange={noop}
    >
      <p>Isi percakapan</p>
    </WorkspaceCard>,
  );

  assert.ok(html.includes("workspace-card"));
  assert.ok(html.includes('role="tabpanel"'));
  assert.ok(html.includes('id="workspace-view-panel"'));
  assert.ok(html.includes('aria-labelledby="workspace-view-tab-percakapan"'));
  assert.ok(html.includes("Isi percakapan"));
});

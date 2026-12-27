import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import { ProjectTable } from "./ProjectTable";

test("wadah_tabel_proyek_dapat_difokus_dan_berlabel", () => {
  const html = renderToStaticMarkup(
    <ProjectTable onDelete={() => {}} projects={[]} />,
  );

  assert.match(
    html,
    /<div[^>]*aria-label="Daftar proyek"[^>]*role="region"[^>]*tabindex="0"/,
  );
  assert.ok(html.includes("Tidak ada proyek pada filter ini."));
});

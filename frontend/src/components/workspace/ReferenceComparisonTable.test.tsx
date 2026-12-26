import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import { ReferenceComparisonTable } from "./ReferenceComparisonTable";

test("wadah_tabel_perbandingan_dapat_difokus_dan_berlabel", () => {
  const html = renderToStaticMarkup(
    <ReferenceComparisonTable heading="Terbit di" rows={[]} />,
  );

  assert.match(
    html,
    /<div[^>]*aria-label="Tabel perbandingan Terbit di"[^>]*role="region"[^>]*tabindex="0"/,
  );
});

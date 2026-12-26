import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import { OutageQueueTable } from "./OutageQueueTable";

test("wadah_antrean_gangguan_dapat_difokus_dan_berlabel", () => {
  const html = renderToStaticMarkup(
    <OutageQueueTable total={0} views={[]} />,
  );

  assert.match(html, /<div[^>]*aria-label="[^"]+"[^>]*role="region"[^>]*tabindex="0"/);
});

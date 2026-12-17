import assert from "node:assert/strict";
import test from "node:test";

import { historyHref } from "./links";

test("historyHref_mempertahankan_skenario_demo_dan_tampilan", () => {
  assert.equal(historyHref("proyek-1", null), "/projects/proyek-1/riwayat");
  assert.equal(
    historyHref("proyek-1", "draf"),
    "/projects/proyek-1/riwayat?skenario=draf",
  );
  assert.equal(
    historyHref("proyek-1", "terkirim", { compareKey: "v2-v3", view: "bandingkan" }),
    "/projects/proyek-1/riwayat?skenario=terkirim&bandingkan=v2-v3",
  );
  assert.equal(
    historyHref("proyek-1", "draf", { view: "bandingkan" }),
    "/projects/proyek-1/riwayat?skenario=draf&tampilan=bandingkan",
  );
  assert.equal(
    historyHref("proyek-1", null, { view: "lampiran" }),
    "/projects/proyek-1/riwayat?lampiran=1",
  );
});

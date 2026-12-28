import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import { StatusBadge } from "@/components/tracking/StatusBadge";

test("status_badge_varian_landing_memakai_warna_status_resmi", () => {
  const html = renderToStaticMarkup(
    <StatusBadge tone="warning" variant="landing">
      Perlu ditinjau
    </StatusBadge>,
  );

  assert.ok(html.includes("bg-landing-review-bg"));
  assert.ok(html.includes("text-landing-review"));
  assert.ok(html.includes("Perlu ditinjau"));
});

test("status_badge_default_tetap_memakai_token_aplikasi", () => {
  const html = renderToStaticMarkup(
    <StatusBadge tone="success">Terverifikasi</StatusBadge>,
  );

  assert.ok(html.includes("bg-success-container"));
  assert.ok(html.includes("text-on-success-container"));
});

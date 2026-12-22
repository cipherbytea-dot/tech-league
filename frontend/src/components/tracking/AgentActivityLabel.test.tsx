import assert from "node:assert/strict";
import test from "node:test";

import { renderToStaticMarkup } from "react-dom/server";

import { AgentActivityLabel } from "@/components/tracking/AgentActivityLabel";
import type { PlanStep } from "@/lib/api/types";

const PLAN: PlanStep[] = [
  {
    action: "read_document",
    label: "Baca dokumen",
    status: "running",
    step: 1,
  },
];

test("AgentActivityLabel merender teks dengan data-text dan aria-live", () => {
  const html = renderToStaticMarkup(
    <AgentActivityLabel plan={PLAN} status="running" />,
  );

  assert.match(html, /class="activity-label activity-glow"/);
  assert.match(html, /data-text="Sedang membaca dokumen…"/);
  assert.match(html, /aria-live="polite"/);
  assert.match(html, />Sedang membaca dokumen…<\/p>/);
});

test("AgentActivityLabel tidak merender apa pun saat run terminal", () => {
  assert.equal(
    renderToStaticMarkup(
      <AgentActivityLabel plan={PLAN} status="completed" />,
    ),
    "",
  );
});

test("AgentActivityLabel memakai teks netral tanpa tahap running", () => {
  const html = renderToStaticMarkup(
    <AgentActivityLabel plan={[]} status="queued" />,
  );

  assert.match(html, /data-text="Sedang meninjau proposal…"/);
  assert.match(html, />Sedang meninjau proposal…<\/p>/);
});

import assert from "node:assert/strict";
import test from "node:test";

import {
  STAGGER_MAX_STEPS,
  STAGGER_STEP_MS,
  scrollBehaviorFor,
  staggerDelayMs,
  staggerStyle,
} from "@/lib/motion";

test("staggerDelayMs_membatasi_delay_pada_langkah_maksimum", () => {
  assert.equal(staggerDelayMs(0), 0);
  assert.equal(staggerDelayMs(1), STAGGER_STEP_MS);
  assert.equal(staggerDelayMs(3), 3 * STAGGER_STEP_MS);
  assert.equal(
    staggerDelayMs(STAGGER_MAX_STEPS + 10),
    STAGGER_MAX_STEPS * STAGGER_STEP_MS,
  );
});

test("staggerDelayMs_menolak_indeks_negatif", () => {
  assert.equal(staggerDelayMs(-2), 0);
});

test("staggerStyle_mengembalikan_animationDelay_dalam_ms", () => {
  assert.deepEqual(staggerStyle(2), { animationDelay: "60ms" });
});

test("scrollBehaviorFor_memilih_smooth_atau_auto", () => {
  assert.equal(scrollBehaviorFor(false), "smooth");
  assert.equal(scrollBehaviorFor(true), "auto");
});

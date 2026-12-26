import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";

import { ProducerControls } from "./ProducerControls";

const noop = async () => {};

test("kendali_peneliti_membedakan_run_otomatis_dan_warisan", () => {
  const automatic = renderToStaticMarkup(
    <ProducerControls
      awaitingApproval={false}
      cancelError={null}
      onCancel={noop}
    />,
  );
  assert.ok(automatic.includes("dicatat otomatis oleh sistem"));
  assert.ok(!automatic.includes("menunggu Persetujuan Final Anda"));

  const legacy = renderToStaticMarkup(
    <ProducerControls
      awaitingApproval
      cancelError={null}
      onCancel={noop}
    />,
  );
  assert.ok(legacy.includes("menunggu Persetujuan Final Anda"));
  assert.ok(!legacy.includes("dicatat otomatis oleh sistem"));
});

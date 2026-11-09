import assert from "node:assert/strict";
import { test } from "node:test";

import { TONE_TO_BADGE } from "./connection-view.ts";
import { describeConnection, type BackendConnection } from "./connection-status.ts";

test("every tone describeConnection can produce has a badge mapping", () => {
  const states: Array<Exclude<BackendConnection, { state: "aborted" }>> = [
    { state: "connected", service: "x" },
    { state: "unavailable" },
    { state: "timeout" },
    { state: "http_error" },
    { state: "invalid_response" },
  ];
  for (const state of states) {
    assert.ok(describeConnection(state).tone in TONE_TO_BADGE);
  }
});

test("ok maps to a success badge and error maps to an error badge", () => {
  assert.equal(TONE_TO_BADGE.ok, "complete");
  assert.equal(TONE_TO_BADGE.error, "error");
});

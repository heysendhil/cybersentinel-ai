import assert from "node:assert/strict";
import { test } from "node:test";

import { createApiClient } from "./client.ts";
import { ApiError } from "./errors.ts";
import { fetchHealth, parseHealthResponse } from "./health.ts";

// Same literal the backend test suite asserts GET /health returns (backend/tests/test_health.py).
const BACKEND_HEALTH_BODY = { status: "ok", service: "CyberSentinel AI" };

test("parses the exact response the backend returns", () => {
  assert.deepEqual(parseHealthResponse(BACKEND_HEALTH_BODY), BACKEND_HEALTH_BODY);
});

test("drops unknown extra fields", () => {
  assert.deepEqual(parseHealthResponse({ ...BACKEND_HEALTH_BODY, extra: "x" }), BACKEND_HEALTH_BODY);
});

test("rejects anything that is not a valid health response", () => {
  const invalid: unknown[] = [
    null,
    undefined,
    "ok",
    42,
    [],
    {},
    { status: "ok" },
    { service: "CyberSentinel AI" },
    { status: "down", service: "CyberSentinel AI" },
    { status: "OK", service: "CyberSentinel AI" },
    { status: "ok", service: 7 },
    { status: "ok", service: "" },
    { status: "ok", service: "x".repeat(101) },
  ];
  for (const body of invalid) {
    assert.throws(
      () => parseHealthResponse(body),
      (error: unknown) => error instanceof ApiError && error.kind === "invalid_response",
    );
  }
});

test("fetchHealth requests /health and returns the validated body", async () => {
  let seenUrl = "";
  const client = createApiClient({
    baseUrl: "http://api.test",
    fetchImpl: async (input) => {
      seenUrl = input;
      return Response.json(BACKEND_HEALTH_BODY);
    },
  });
  assert.deepEqual(await fetchHealth(client), BACKEND_HEALTH_BODY);
  assert.equal(seenUrl, "http://api.test/health");
});

test("fetchHealth rejects a healthy-looking 200 with the wrong shape", async () => {
  const client = createApiClient({ baseUrl: "http://api.test", fetchImpl: async () => Response.json({ ok: true }) });
  await assert.rejects(fetchHealth(client), (error: unknown) => error instanceof ApiError && error.kind === "invalid_response");
});

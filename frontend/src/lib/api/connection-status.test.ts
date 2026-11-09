import assert from "node:assert/strict";
import { test } from "node:test";

import { createApiClient, type FetchLike } from "./client.ts";
import { checkBackendConnection, describeConnection, type BackendConnection } from "./connection-status.ts";

const clientFor = (fetchImpl: FetchLike, timeoutMs = 1000) =>
  createApiClient({ baseUrl: "http://api.test", timeoutMs, fetchImpl });

test("connected when the backend reports healthy", async () => {
  const client = clientFor(async () => Response.json({ status: "ok", service: "CyberSentinel AI" }));
  assert.deepEqual(await checkBackendConnection(client), { state: "connected", service: "CyberSentinel AI" });
});

test("unavailable when the backend cannot be reached", async () => {
  const client = clientFor(async () => {
    throw new TypeError("fetch failed");
  });
  assert.deepEqual(await checkBackendConnection(client), { state: "unavailable" });
});

test("http_error when the backend answers with an error status", async () => {
  const client = clientFor(async () => Response.json({ error: { code: "internal_error" } }, { status: 500 }));
  assert.deepEqual(await checkBackendConnection(client), { state: "http_error" });
});

test("invalid_response for a malformed or unexpected body", async () => {
  assert.deepEqual(await checkBackendConnection(clientFor(async () => new Response("nope"))), {
    state: "invalid_response",
  });
  assert.deepEqual(await checkBackendConnection(clientFor(async () => Response.json({ status: "weird" }))), {
    state: "invalid_response",
  });
});

test("timeout when the backend is too slow", async () => {
  const client = clientFor(() => new Promise<Response>(() => {}), 20);
  assert.deepEqual(await checkBackendConnection(client), { state: "timeout" });
});

test("aborted when the caller cancels", async () => {
  const controller = new AbortController();
  controller.abort();
  const client = clientFor(async () => Response.json({ status: "ok", service: "x" }));
  assert.deepEqual(await checkBackendConnection(client, controller.signal), { state: "aborted" });
});

test("unexpected non-ApiError failures still resolve to unavailable", async () => {
  const client = { get: async () => Promise.reject(new Error("boom")) };
  assert.deepEqual(await checkBackendConnection(client), { state: "unavailable" });
});

test("describeConnection: connected is ok, every failure is an error", () => {
  const connected = describeConnection({ state: "connected", service: "CyberSentinel AI" });
  assert.equal(connected.tone, "ok");
  assert.match(connected.detail, /CyberSentinel AI/);

  const failures: Array<Exclude<BackendConnection, { state: "connected" | "aborted" }>> = [
    { state: "unavailable" },
    { state: "timeout" },
    { state: "http_error" },
    { state: "invalid_response" },
  ];
  const titles = new Set<string>();
  for (const failure of failures) {
    const description = describeConnection(failure);
    assert.equal(description.tone, "error");
    titles.add(description.title);
  }
  assert.equal(titles.size, failures.length, "each failure has a distinct, clear title");
});

test("user-facing text never contains internal error details", () => {
  const states: Array<Exclude<BackendConnection, { state: "aborted" }>> = [
    { state: "connected", service: "CyberSentinel AI" },
    { state: "unavailable" },
    { state: "timeout" },
    { state: "http_error" },
    { state: "invalid_response" },
  ];
  for (const state of states) {
    const { title, detail } = describeConnection(state);
    assert.doesNotMatch(`${title} ${detail}`, /ECONNREFUSED|Traceback|stack|Error:|\b[45]\d\d\b|localhost|127\.0\.0\.1/);
  }
});

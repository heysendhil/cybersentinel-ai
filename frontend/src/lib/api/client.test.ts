import assert from "node:assert/strict";
import { test } from "node:test";

import { classifyRequestFailure, createApiClient, type FetchLike } from "./client.ts";
import { ApiError } from "./errors.ts";

const identity = (data: unknown) => data;

function jsonFetch(body: unknown, init?: ResponseInit): FetchLike {
  return async () => Response.json(body, init);
}

async function rejection(promise: Promise<unknown>): Promise<ApiError> {
  try {
    await promise;
  } catch (error) {
    assert.ok(error instanceof ApiError, `expected ApiError, got ${String(error)}`);
    return error;
  }
  assert.fail("expected the promise to reject");
}

test("returns the parsed body on success", async () => {
  const client = createApiClient({ baseUrl: "http://api.test", fetchImpl: jsonFetch({ status: "ok" }) });
  assert.deepEqual(await client.get("/health", identity), { status: "ok" });
});

test("sends a credential-free JSON GET to baseUrl + path", async () => {
  let seenUrl = "";
  let seenInit: RequestInit | undefined;
  const client = createApiClient({
    baseUrl: "http://api.test/",
    fetchImpl: async (input, init) => {
      seenUrl = input;
      seenInit = init;
      return Response.json({});
    },
  });
  await client.get("/health", identity);
  assert.equal(seenUrl, "http://api.test/health");
  assert.equal(seenInit?.method, "GET");
  assert.equal(seenInit?.credentials, "omit");
  assert.deepEqual(seenInit?.headers, { Accept: "application/json" });
  assert.equal(seenInit?.body, undefined);
});

test("keeps a path prefix in the base URL", async () => {
  let seenUrl = "";
  const client = createApiClient({
    baseUrl: "https://gateway.test/backend//",
    fetchImpl: async (input) => {
      seenUrl = input;
      return Response.json({});
    },
  });
  await client.get("/health", identity);
  assert.equal(seenUrl, "https://gateway.test/backend/health");
});

test("does not leave the timeout timer running after success", async () => {
  // A 60s timer left behind would keep this test process alive far past the suite's expected runtime.
  const client = createApiClient({ baseUrl: "http://api.test", timeoutMs: 60_000, fetchImpl: jsonFetch({}) });
  await client.get("/health", identity);
});

test("non-2xx responses become http_error without exposing the body", async () => {
  const leaky = { detail: "Traceback: password=hunter2 at /srv/app/db.py" };
  for (const status of [400, 404, 500, 503]) {
    const client = createApiClient({ baseUrl: "http://api.test", fetchImpl: jsonFetch(leaky, { status }) });
    const error = await rejection(client.get("/health", identity));
    assert.equal(error.kind, "http_error");
    assert.equal(error.status, status);
    assert.doesNotMatch(error.message, /hunter2|Traceback|db\.py/);
  }
});

test("network failures become unavailable and discard the underlying message", async () => {
  const client = createApiClient({
    baseUrl: "http://api.test",
    fetchImpl: async () => {
      throw new TypeError("fetch failed: ECONNREFUSED 10.0.0.5:8000 secret-internal-host");
    },
  });
  const error = await rejection(client.get("/health", identity));
  assert.equal(error.kind, "unavailable");
  assert.doesNotMatch(error.message, /ECONNREFUSED|10\.0\.0\.5|secret-internal-host/);
});

test("invalid JSON becomes invalid_response", async () => {
  const client = createApiClient({ baseUrl: "http://api.test", fetchImpl: async () => new Response("<html>oops") });
  assert.equal((await rejection(client.get("/health", identity))).kind, "invalid_response");
});

test("a body that fails validation becomes invalid_response", async () => {
  const client = createApiClient({ baseUrl: "http://api.test", fetchImpl: jsonFetch({ unexpected: true }) });
  const strict = (data: unknown) => {
    throw new Error(`rejecting ${JSON.stringify(data)} with internal details`);
  };
  const error = await rejection(client.get("/health", strict));
  assert.equal(error.kind, "invalid_response");
  assert.doesNotMatch(error.message, /internal details/);
});

test("times out when the request never completes and honours the abort signal", async () => {
  let sawAbort = false;
  const client = createApiClient({
    baseUrl: "http://api.test",
    timeoutMs: 20,
    fetchImpl: (_input, init) =>
      new Promise((_resolve, reject) => {
        init?.signal?.addEventListener("abort", () => {
          sawAbort = true;
          reject(new DOMException("aborted", "AbortError"));
        });
      }),
  });
  assert.equal((await rejection(client.get("/health", identity))).kind, "timeout");
  assert.equal(sawAbort, true);
});

test("times out even if the fetch implementation ignores the abort signal", async () => {
  const client = createApiClient({
    baseUrl: "http://api.test",
    timeoutMs: 20,
    fetchImpl: () => new Promise<Response>(() => {}),
  });
  assert.equal((await rejection(client.get("/health", identity))).kind, "timeout");
});

test("times out when the body never finishes arriving", async () => {
  const client = createApiClient({
    baseUrl: "http://api.test",
    timeoutMs: 20,
    fetchImpl: async () => ({ ok: true, json: () => new Promise(() => {}) }) as unknown as Response,
  });
  assert.equal((await rejection(client.get("/health", identity))).kind, "timeout");
});

test("caller cancellation is reported as aborted, not as an outage", async () => {
  const controller = new AbortController();
  const client = createApiClient({
    baseUrl: "http://api.test",
    fetchImpl: (_input, init) =>
      new Promise((_resolve, reject) => {
        init?.signal?.addEventListener("abort", () => reject(new DOMException("aborted", "AbortError")));
      }),
  });
  const pending = rejection(client.get("/health", identity, { signal: controller.signal }));
  controller.abort();
  assert.equal((await pending).kind, "aborted");
});

test("an already-aborted signal never calls fetch", async () => {
  let called = false;
  const controller = new AbortController();
  controller.abort();
  const client = createApiClient({
    baseUrl: "http://api.test",
    fetchImpl: async () => {
      called = true;
      return Response.json({});
    },
  });
  assert.equal((await rejection(client.get("/health", identity, { signal: controller.signal }))).kind, "aborted");
  assert.equal(called, false);
});

test("rejects paths that could leave the configured backend", async () => {
  let called = false;
  const client = createApiClient({
    baseUrl: "http://api.test",
    fetchImpl: async () => {
      called = true;
      return Response.json({});
    },
  });
  for (const path of ["health", "//evil.test/health", "https://evil.test/health", ""]) {
    await assert.rejects(client.get(path, identity), /must start with a single/);
  }
  assert.equal(called, false);
});

// --- classifyRequestFailure: the pure error-classification policy, tested without timers/races ---

test("classifyRequestFailure passes an existing ApiError through unchanged", () => {
  const original = new ApiError("http_error", "Backend returned an error status", 503);
  const classified = classifyRequestFailure(original, { timedOut: false, callerAborted: false });
  assert.equal(classified, original);
});

test("classifyRequestFailure reports timeout when the timer fired, even if the race settled with a raw error", () => {
  const classified = classifyRequestFailure(new TypeError("whatever"), { timedOut: true, callerAborted: false });
  assert.equal(classified.kind, "timeout");
});

test("classifyRequestFailure reports aborted when the caller cancelled and no timeout fired", () => {
  const classified = classifyRequestFailure(new DOMException("aborted", "AbortError"), {
    timedOut: false,
    callerAborted: true,
  });
  assert.equal(classified.kind, "aborted");
});

test("classifyRequestFailure prefers timeout over caller-abort when both flags are set", () => {
  // Matches the implementation: a timeout always calls controller.abort() itself, so if the timer
  // fired, "timeout" is the more accurate explanation even though the signal also looks aborted.
  const classified = classifyRequestFailure(new Error("network down"), { timedOut: true, callerAborted: true });
  assert.equal(classified.kind, "timeout");
});

test("classifyRequestFailure falls back to unavailable for a plain network failure", () => {
  const classified = classifyRequestFailure(new TypeError("fetch failed"), { timedOut: false, callerAborted: false });
  assert.equal(classified.kind, "unavailable");
  assert.doesNotMatch(classified.message, /fetch failed/);
});

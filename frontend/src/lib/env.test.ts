import assert from "node:assert/strict";
import { test } from "node:test";

import { DEFAULT_API_BASE_URL, getApiBaseUrl, parseApiBaseUrl } from "./env.ts";

test("uses the local default when unset or blank", () => {
  assert.equal(parseApiBaseUrl(undefined), DEFAULT_API_BASE_URL);
  assert.equal(parseApiBaseUrl(""), DEFAULT_API_BASE_URL);
  assert.equal(parseApiBaseUrl("   "), DEFAULT_API_BASE_URL);
});

test("accepts http and https URLs and strips trailing slashes", () => {
  assert.equal(parseApiBaseUrl("https://api.example.test"), "https://api.example.test");
  assert.equal(parseApiBaseUrl("http://localhost:8000/"), "http://localhost:8000");
  assert.equal(parseApiBaseUrl("https://api.example.test/v1//"), "https://api.example.test/v1");
});

test("rejects invalid or unsafe values", () => {
  assert.throws(() => parseApiBaseUrl("not a url"), /valid absolute URL/);
  assert.throws(() => parseApiBaseUrl("/relative/path"), /valid absolute URL/);
  assert.throws(() => parseApiBaseUrl("ftp://files.example.test"), /http or https/);
  assert.throws(() => parseApiBaseUrl("javascript:alert(1)"), /http or https/);
  assert.throws(() => parseApiBaseUrl("https://user:pass@api.example.test"), /credentials/);
});

test("getApiBaseUrl reads NEXT_PUBLIC_API_BASE_URL, falling back to the default when unset", () => {
  const original = process.env.NEXT_PUBLIC_API_BASE_URL;
  try {
    delete process.env.NEXT_PUBLIC_API_BASE_URL;
    assert.equal(getApiBaseUrl(), DEFAULT_API_BASE_URL);

    process.env.NEXT_PUBLIC_API_BASE_URL = "https://api.example.test/";
    assert.equal(getApiBaseUrl(), "https://api.example.test");
  } finally {
    if (original === undefined) {
      delete process.env.NEXT_PUBLIC_API_BASE_URL;
    } else {
      process.env.NEXT_PUBLIC_API_BASE_URL = original;
    }
  }
});

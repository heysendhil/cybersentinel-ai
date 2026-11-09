#!/usr/bin/env node
/**
 * Build-based rendering smoke check.
 *
 * Node's built-in test runner (used for `npm test`) cannot import .tsx files at all — it has no JSX
 * transform — so genuine component-level rendering tests aren't practical without adding a browser or
 * JSDOM-based test framework (deliberately deferred; see frontend/README.md and plan.md P15-T01, which
 * schedules choosing an E2E tool). This script is the practical substitute for this phase: it runs the
 * *real* Next.js renderer (via `next build`'s static prerendering) and checks the actual HTML output.
 *
 * Deterministic, no network access, no external services: `next build` only reads local source files.
 *
 * Usage: npm run build && node scripts/check-rendered-output.mjs
 */

import { readFileSync, existsSync } from "node:fs";
import { join } from "node:path";

const APP_DIR = join(import.meta.dirname, "..", ".next", "server", "app");

const NAV_SLUGS = [
  "dashboard",
  "incidents",
  "alerts",
  "investigations",
  "threat-intelligence",
  "analytics",
  "ai-soc-analyst",
];

// Patterns that would indicate the home page is presenting fabricated security data as real.
const FABRICATED_DATA_PATTERNS = [
  /\b\d+\s*(open|active|critical|high|medium|low)?\s*(incidents?|alerts?|threats?)\b/i,
  /\bMTTR\b/i,
  /\brisk score\b/i,
];

let failures = 0;

function read(file) {
  const path = join(APP_DIR, file);
  if (!existsSync(path)) {
    throw new Error(`Expected build output not found: ${path} (did you run \`npm run build\` first?)`);
  }
  return readFileSync(path, "utf-8");
}

function check(label, condition) {
  if (condition) {
    console.log(`  ok  - ${label}`);
  } else {
    console.log(`  FAIL - ${label}`);
    failures += 1;
  }
}

console.log("Checking the home page (index.html)...");
const home = read("index.html");
check("shows the project name", home.includes("CyberSentinel AI"));
check(
  "shows the project subtitle",
  home.includes("Proactive Cybersecurity Threat Detection &amp; Response Platform"),
);
check("shows the current phase", home.includes("Phase 1 — Project Foundation"));
check("states this is a foundation build with no security data", home.includes("no security data"));
check("shows the backend connectivity panel (pre-effect: Checking…)", home.includes("Checking…"));
for (const slug of NAV_SLUGS) {
  check(`links to /${slug}`, home.includes(`href="/${slug}"`));
}
for (const pattern of FABRICATED_DATA_PATTERNS) {
  check(`does not contain fabricated data matching ${pattern}`, !pattern.test(home));
}

console.log("Checking each placeholder section page...");
for (const slug of NAV_SLUGS) {
  const page = read(`${slug}.html`);
  check(`/${slug} is labelled as a planned, not-implemented placeholder`, page.includes("Planned — not implemented"));
  for (const pattern of FABRICATED_DATA_PATTERNS) {
    check(`/${slug} does not contain fabricated data matching ${pattern}`, !pattern.test(page));
  }
}

console.log("Checking the 404 page...");
const notFound = read("_not-found.html");
check("shows a not-found message", notFound.includes("Page not found"));

if (failures > 0) {
  console.error(`\n${failures} rendering check(s) failed.`);
  process.exit(1);
}
console.log("\nAll rendering checks passed.");

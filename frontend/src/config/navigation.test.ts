import assert from "node:assert/strict";
import { test } from "node:test";

import { NAV_ITEMS, findNavItem, isActiveNavItem } from "./navigation.ts";

const REQUIRED_LABELS = [
  "Dashboard",
  "Incidents",
  "Alerts",
  "Investigations",
  "Threat Intelligence",
  "Analytics",
  "AI SOC Analyst",
];

test("navigation contains exactly the planned sections, in order", () => {
  assert.deepEqual(
    NAV_ITEMS.map((navItem) => navItem.label),
    REQUIRED_LABELS,
  );
});

test("slugs and hrefs are unique and consistent", () => {
  const slugs = NAV_ITEMS.map((navItem) => navItem.slug);
  assert.equal(new Set(slugs).size, slugs.length);
  for (const navItem of NAV_ITEMS) {
    assert.match(navItem.slug, /^[a-z0-9]+(-[a-z0-9]+)*$/);
    assert.equal(navItem.href, `/${navItem.slug}`);
    assert.ok(navItem.description.length > 0);
    assert.ok(navItem.plannedPhase.startsWith("Phase"));
  }
});

test("findNavItem resolves known slugs only", () => {
  assert.equal(findNavItem("incidents")?.label, "Incidents");
  assert.equal(findNavItem("does-not-exist"), undefined);
});

// Navigation-shell logic: which item (if any) is "current" for a given pathname. Extracted from
// Sidebar so it is testable without a Next.js router context.
test("isActiveNavItem matches only the item whose href equals the pathname", () => {
  const incidents = findNavItem("incidents")!;
  const alerts = findNavItem("alerts")!;
  assert.equal(isActiveNavItem(incidents, "/incidents"), true);
  assert.equal(isActiveNavItem(incidents, "/alerts"), false);
  assert.equal(isActiveNavItem(incidents, "/incidents/"), false); // no trailing-slash match
  assert.equal(isActiveNavItem(incidents, "/"), false);
  assert.equal(isActiveNavItem(incidents, null), false); // usePathname() can be null before mount
  assert.equal(isActiveNavItem(alerts, "/alerts"), true);
});

test("exactly one nav item is active for each of its own routes, and none for the home route", () => {
  for (const current of NAV_ITEMS) {
    const activeCount = NAV_ITEMS.filter((navItem) => isActiveNavItem(navItem, current.href)).length;
    assert.equal(activeCount, 1, `expected exactly one active item for ${current.href}`);
  }
  assert.equal(NAV_ITEMS.filter((navItem) => isActiveNavItem(navItem, "/")).length, 0);
});

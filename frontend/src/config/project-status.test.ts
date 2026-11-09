import assert from "node:assert/strict";
import { test } from "node:test";

import { NOT_YET_IMPLEMENTED, PHASES, STATUS_LABELS } from "./project-status.ts";

// plan.md Phase 1 and Phase 2 task IDs and titles, in plan order. Status tracking must not invent or
// reorder tasks.
const PLAN_TASKS = [
  ["P1-T01", "Repository structure and conventions"],
  ["P1-T02", "Configuration and secrets management approach"],
  ["P1-T03", "Backend skeleton and observability baseline"],
  ["P1-T04", "Frontend skeleton and quality gates"],
  ["P2-T01", "Domain model and ERD"],
  ["P2-T02", "Schema and migrations"],
  ["P2-T03", "Audit log design and append-only enforcement"],
  ["P2-T04", "Authentication and RBAC"],
];

const allTasks = PHASES.flatMap((phase) => phase.tasks);

test("tasks use plan.md's IDs and titles, in plan order", () => {
  assert.deepEqual(
    allTasks.map((task) => [task.id, task.name]),
    PLAN_TASKS,
  );
});

test("every task status has a display label", () => {
  for (const task of allTasks) {
    assert.ok(STATUS_LABELS[task.status], `${task.id} has no label for status ${task.status}`);
  }
});

test("in-progress tasks explain what is still outstanding", () => {
  for (const task of allTasks.filter((t) => t.status === "in-progress")) {
    assert.match(task.note ?? "", /Outstanding:/, `${task.id} must say what is outstanding`);
  }
});

test("schema and migrations are not shown as complete", () => {
  const p2t02 = allTasks.find((task) => task.id === "P2-T02");
  assert.notEqual(p2t02?.status, "complete");
  assert.ok(NOT_YET_IMPLEMENTED.some((item) => item.includes("migrations")));
});

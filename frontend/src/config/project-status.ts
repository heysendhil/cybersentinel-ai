/**
 * Static, manually maintained description of implementation progress.
 * This is project status, not live system data, and is labelled as such where it is displayed.
 *
 * Task IDs and titles are plan.md's (the approved plan), and must stay in its order. Phase 1 was
 * delivered as twelve smaller working tasks; the root README maps them onto P1-T01..P1-T04.
 */
export type TaskStatus = "complete" | "in-progress" | "not-started";

export type ProjectTask = {
  readonly id: string;
  readonly name: string;
  readonly status: TaskStatus;
  /** What is done and what is still outstanding, when the status alone would be misleading. */
  readonly note?: string;
};

export type ProjectPhase = {
  readonly name: string;
  readonly tasks: readonly ProjectTask[];
};

export const CURRENT_PHASE = "Phase 2 — Database & Data Models (in progress)";

export const PHASES: readonly ProjectPhase[] = [
  {
    name: "Phase 1 — Project Foundation",
    tasks: [
      {
        id: "P1-T01",
        name: "Repository structure and conventions",
        status: "in-progress",
        note:
          "Deliverables done: module layout and purpose statements, dependency-direction rules (ADR-0001) with an " +
          "automated check, coding standards, branch and commit conventions, ADR template, .gitignore. " +
          "Outstanding: peer review against NFR-01 and merge.",
      },
      { id: "P1-T02", name: "Configuration and secrets management approach", status: "complete" },
      { id: "P1-T03", name: "Backend skeleton and observability baseline", status: "complete" },
      { id: "P1-T04", name: "Frontend skeleton and quality gates", status: "complete" },
    ],
  },
  {
    name: "Phase 2 — Database & Data Models",
    tasks: [
      { id: "P2-T01", name: "Domain model and ERD", status: "not-started" },
      {
        id: "P2-T02",
        name: "Schema and migrations",
        status: "in-progress",
        note:
          "Groundwork done: PostgreSQL connectivity, SQLAlchemy engine, session factory, declarative Base " +
          "and request-scoped session dependency. Outstanding: migrations, constraints, indexes, database roles.",
      },
      { id: "P2-T03", name: "Audit log design and append-only enforcement", status: "not-started" },
      { id: "P2-T04", name: "Authentication and RBAC", status: "not-started" },
    ],
  },
];

export const STATUS_LABELS: Readonly<Record<TaskStatus, string>> = {
  complete: "Complete",
  "in-progress": "In progress",
  "not-started": "Not started",
};

export const NOT_YET_IMPLEMENTED: readonly string[] = [
  "Security event ingestion and detection",
  "Alerts and incidents",
  "AI investigation agents",
  "Threat intelligence and MITRE ATT&CK mapping",
  "Knowledge retrieval (RAG)",
  "Risk assessment and response recommendations",
  "Human approval workflow",
  "Authentication and access control",
  "Database schema, migrations and domain models",
];

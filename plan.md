# CyberSentinel AI — Implementation Plan

**Proactive Cybersecurity Threat Detection & Response Platform**

| Item | Value |
|---|---|
| Document | plan.md (HOW) |
| Upstream | understanding.md (WHAT + WHY) — requirement IDs referenced below |
| Downstream | test.md (HOW TO PROVE IT) — test IDs referenced below |
| Status | Draft for review — implementation in progress; per-task status is tracked in README.md (Development Status) |
| Rule | Documentation only. This plan contains no application source code. |

---

## 0. Plan Conventions

### 0.1 Guiding qualities
Modularity · Testability · Security · Observability · Maintainability · Explainability · Least privilege · Human governance.

### 0.2 Non-negotiable rules for every phase
1. **READ-ONLY BY DEFAULT.** No agent or tool performs destructive actions. Approved actions produce only a *simulated execution* record in the MVP (HI-06).
2. **Deterministic first.** Detection, severity, authorization and approval never depend solely on an LLM (AI-03).
3. **Every LLM output is schema-validated** before use (AI-02, SEC-14).
4. **All external content is untrusted data** (events, logs, TI text, documents, chat) (AG-09, SEC-10).
5. **Every security-relevant action is audited** (SEC-07, AUD-01).
6. **Tests are written with the feature**, not after; each phase's tests are listed and mapped to test.md.
7. **Provenance labels** (Detection / Evidence / Threat Intel / AI Analysis / Recommendation) are carried in data models from the start (§5 of understanding.md).

### 0.3 Technology justification (nothing without a reason)

| Technology | Reason for inclusion | Notes / restraint |
|---|---|---|
| Python | Ecosystem for AI, ML and security tooling; team skills | Typed; linted |
| FastAPI | Typed request/response validation, async, auto OpenAPI for API testing | Pydantic models give schema validation (SEC-08) |
| Next.js + TypeScript | Required UI direction; typed component contracts for a data-dense SOC UI | Keep dependencies minimal; no state library unless proven needed |
| PostgreSQL | Relational integrity for events/alerts/incidents/audit/approvals; one durable store | Also hosts vectors if pgvector chosen |
| pgvector **or** ChromaDB | Vector similarity for RAG. **Default recommendation: pgvector** — one datastore, transactional, fewer moving parts. ChromaDB only if pgvector proves inadequate. Decision recorded in P9-T03 | Retrieval sits behind an interface (R-09) |
| LangGraph | Explicit stateful workflow graphs, routing, persistence, step control — matches AG-01/AG-06 | Core orchestration |
| LangChain (where appropriate) | Only for integrations that save effort (e.g., embeddings/model wrappers, text splitting). Not required for core logic | Avoid deep coupling; wrap behind own interfaces |
| LLM abstraction layer | Provider-swappable, stub-able for deterministic tests (AI-01, NFR-02) | Own thin interface |
| Embeddings (abstraction) | Required for RAG (AI-08) | Local or hosted, swappable |
| Scikit-learn (where appropriate) | Advisory anomaly baselining for data-transfer/login behavior (FR-22, COULD HAVE) | Optional; never sole decision-maker; only after MUST items |
| Docker + Docker Compose | Reproducible local deployment and demo (NFR-04) | No Kubernetes in MVP |
| Pytest | Backend unit/integration/API tests | Plus HTTP client for API tests |
| End-to-end test tool (browser-driven, e.g., Playwright) | Required for E2E UI verification of the demo (test.md §27) | Selection confirmed in P15-T01; only E2E addition |
| JWT-based auth with local users | Simple, testable authentication for MVP (SEC-03); SSO is FUTURE | No external IdP in MVP |
| In-process rate limiter | Meets SEC-18 without adding infrastructure | No Redis/queue in MVP |
| Background task runner inside backend | Runs investigations asynchronously without a message broker | Revisit if scale demands (NFR-09) |

**Deliberately NOT introduced:** message brokers, Kubernetes, service mesh, separate microservices per agent, graph databases, external SIEM/SOAR products, model fine-tuning.

### 0.4 Task template
Every task lists: Task ID · Task name · Objective · Dependencies · Implementation requirements · Expected output · Validation · Acceptance criteria · Definition of Done.
Generic **Definition of Done** for all tasks (in addition to the task-specific DoD): code reviewed; lint/type checks pass; tests written and passing; audit/logging hooks in place where relevant; docs updated; no secrets committed.

### 0.5 Requirement coverage map (understanding.md → plan.md)

| Requirement group | Covered by tasks |
|---|---|
| FR-01, FR-02, FR-17 | P3-T01..T04 |
| FR-03, FR-04, FR-05 | P4-T01..T05, P5-T01 |
| FR-06, FR-07 | P5-T02..T04 |
| FR-08, AG-01..AG-11 | P6-T01..T04, P7-T01..T04 |
| FR-09, TI-01..TI-08 | P8-T01..T03 |
| FR-10, RAG-01..RAG-10 | P9-T02..T05 |
| FR-11, MA-01..MA-05 | P4-T02..T04 (rule mapping), P9-T01, P9-T04 |
| FR-12, EXP-03 | P10-T01..T03 |
| FR-13, FR-14, HI-01..HI-09 | P11-T01..T04 |
| FR-15, FR-19, OBS-04 | P12-T01..T05 |
| FR-16 | P13-T01..T03 |
| FR-18, FR-20, FR-21 | P14-T01..T03, P12-T03 (feedback) |
| FR-22 | Optional stretch inside P14 / P15 (COULD HAVE; see P14-T01 note) |
| SEC-01..SEC-21, AUD, PRV | P1-T02, P2-T03, P2-T04, P3-T04, P6-T04, P7-T03, P9-T05, P13-T03, P15-T01..T05, P16-T02 |
| NFR, OBS | P1-T03, P1-T04, P15-T04, P16-T01 |
| FUTURE items (FR-23..25, HI-09, SEC-21, NFR-10, TI-08) | Explicitly deferred; documented in P16-T04 |

---

# Phase 1 — Project Foundation

- **Objective:** Establish repository structure, conventions, configuration/secrets approach, and runnable skeletons with quality gates.
- **Business purpose:** A stable, secure base prevents rework and enforces governance from day one.
- **Technical scope:** Repo layout; config; backend skeleton (FastAPI); frontend skeleton (Next.js/TS); lint/type/test tooling; logging baseline.
- **Dependencies:** None (approved documentation trio).
- **Expected deliverables:** Repo layout, coding standards, config/secrets guide, backend and frontend skeletons with health endpoints, CI-ready quality commands.
- **Acceptance criteria:** Fresh clone builds and runs skeletons; health checks pass; no secrets in repository; quality gates run.
- **Required tests:** Health endpoint test; config-loading tests; lint/type gates (test.md §3, §5, §20).
- **Definition of Done:** All P1 tasks done; conventions documented; a new developer can start both skeletons using documented steps.

### P1-T01 — Repository structure and conventions
- **Objective:** Define a modular layout separating API, detection, agents, RAG, threat intel, approvals, and UI.
- **Dependencies:** None.
- **Implementation requirements:** Directory layout with module boundaries and dependency direction rules (detection must not import agent code); coding standards (typing, naming, error handling); branch and commit conventions; ADR (decision record) folder; `.gitignore` covering secrets and local data.
- **Expected output:** Layout documented in README/ADR; empty module packages with purpose statements.
- **Validation:** Peer review against NFR-01; dependency-direction check documented.
- **Acceptance criteria:** Layout maps 1:1 to architecture principles; ADR template exists; secrets patterns ignored.
- **Definition of Done:** Reviewed and merged; referenced by later tasks.

### P1-T02 — Configuration and secrets management approach
- **Objective:** Externalize configuration and establish secret handling (SEC-05).
- **Dependencies:** P1-T01.
- **Implementation requirements:** Typed configuration loaded from environment; separate example env file with placeholder values only; rules: no secrets in code, images or logs; log redaction requirement; configuration for thresholds/limits designed to be overridable (NFR-03); startup fails safely when required secrets are missing.
- **Expected output:** Config specification, example env template, secrets policy note.
- **Validation:** Config tests for missing/invalid values; repository secret-scan check.
- **Acceptance criteria:** App refuses to start with missing critical secrets; example file contains no real secrets; logs never print secret values.
- **Definition of Done:** Tests pass; scan clean; policy documented.

### P1-T03 — Backend skeleton and observability baseline
- **Objective:** Runnable FastAPI service with health/readiness, structured logging and correlation IDs (OBS-01, OBS-02).
- **Dependencies:** P1-T01, P1-T02.
- **Implementation requirements:** Application factory; `/health` and `/ready` endpoints; request-ID middleware; structured JSON logs; uniform error envelope that does not leak internals (SEC-09); request size limit.
- **Expected output:** Service starts; health/readiness respond; logs include correlation IDs.
- **Validation:** API tests for health, error envelope and oversized request rejection.
- **Acceptance criteria:** Errors return the standard envelope; correlation ID appears in response header and logs.
- **Definition of Done:** Tests green; documented run steps.

### P1-T04 — Frontend skeleton and quality gates
- **Objective:** Runnable Next.js/TypeScript shell with strict typing, linting, and a testing harness.
- **Dependencies:** P1-T01.
- **Implementation requirements:** Strict TypeScript; lint/format rules; layout shell with placeholder navigation; API client module boundary (all backend calls through one typed client); security headers configuration planned; unit-test harness.
- **Expected output:** Frontend starts; placeholder pages; passing lint/type/unit gates.
- **Validation:** Build succeeds; sample component test passes.
- **Acceptance criteria:** No `any`-typed API boundaries; single API client module exists.
- **Definition of Done:** Gates pass in a clean environment.

---

# Phase 2 — Database & Data Models

- **Objective:** Design and specify the persistent model (events, alerts, incidents, investigations, recommendations, approvals, users/roles, audit, knowledge metadata) and enforce authentication/RBAC.
- **Business purpose:** Data integrity and provenance underpin explainability, auditability and governance.
- **Technical scope:** PostgreSQL schema; migrations tooling; audit log design; authentication and RBAC.
- **Dependencies:** Phase 1.
- **Expected deliverables:** ERD, migrations (later), repository layer specification, audit design, auth/RBAC specification.
- **Acceptance criteria:** Schema supports the full data flow; audit is append-only; RBAC enforced on API in later phases via reusable dependency.
- **Required tests:** Migration up/down; constraint tests; audit immutability; auth/RBAC tests (test.md §4, §18, §19).
- **Definition of Done:** All P2 tasks done; schema reviewed against understanding.md §26.

### P2-T01 — Domain model and ERD
- **Objective:** Define entities and relationships with provenance fields.
- **Dependencies:** P1-T01.
- **Implementation requirements:** Entities: SecurityEvent (normalized + raw ref), DetectionRule, SeverityPolicy (versioned), Alert, Incident (+ history), Investigation (+ step trace), Finding (with provenance type and evidence links), IndicatorEnrichment, KnowledgeDocument/Chunk (+ trust tier), Recommendation, Approval, ExecutionRecord (simulated), User, Role, AuditLog, ChatSession/Message, Feedback. Provenance enum: DETECTION, EVIDENCE, THREAT_INTEL, AI_ANALYSIS, RECOMMENDATION.
- **Expected output:** ERD and data dictionary.
- **Validation:** Walk the demo scenario through the model on paper; every displayed fact traces to a source entity.
- **Acceptance criteria:** No entity lacks ownership/lifecycle definition; provenance is modeled for every finding.
- **Definition of Done:** ERD reviewed and approved.

### P2-T02 — Schema and migrations
- **Objective:** Translate the model into versioned, reversible database migrations.
- **Dependencies:** P2-T01.
- **Implementation requirements:** Migration tooling; constraints (foreign keys, NOT NULL, enums, unique keys); indexes on query paths (time, entity, status); least-privilege database roles (app role cannot alter schema or delete audit rows); vector extension enablement deferred to P9-T03.
- **Expected output:** Migration set and role definitions.
- **Validation:** Up/down migration test on empty database; constraint violation tests.
- **Acceptance criteria:** Fresh database reaches current schema from migrations alone; app role lacks DDL rights.
- **Definition of Done:** Tests pass; role model documented.

### P2-T03 — Audit log design and append-only enforcement
- **Objective:** Guarantee reliable audit trails (SEC-07, AUD-01..AUD-03).
- **Dependencies:** P2-T02.
- **Implementation requirements:** Audit schema (actor, action, target, outcome, timestamp, source IP, correlation ID, details); database-level prevention of UPDATE/DELETE for app role; audit-writer service interface used by all modules; sensitive values redacted before write; optional hash chain design noted (AUD-04, COULD HAVE).
- **Expected output:** Audit service contract and enforcement.
- **Validation:** Attempted update/delete fails; audit write occurs for a sample action.
- **Acceptance criteria:** Audit records cannot be modified by the application role; every audited action includes correlation ID.
- **Definition of Done:** Immutability tests pass.

### P2-T04 — Authentication and RBAC
- **Objective:** Implement login, token handling and role-based authorization (SEC-02, SEC-03, SEC-04).
- **Dependencies:** P2-T02, P2-T03, P1-T03.
- **Implementation requirements:** Local user store with strong password hashing; short-lived tokens; roles `viewer`, `analyst`, `responder`, `soc_lead`, `engineer`, `auditor`, `admin` and a permission matrix (admin does not implicitly approve); reusable authorization dependency; login rate limiting and lockout policy (SEC-18); auth events audited; seed users for demo only via documented dev procedure.
- **Expected output:** Auth endpoints, permission matrix, authorization guard.
- **Validation:** Auth/authz tests for every role against a representative endpoint set; brute-force login rate-limit test on the platform itself.
- **Acceptance criteria:** Unauthenticated requests are rejected (except health); role checks enforced server-side; failed logins audited; tokens expire.
- **Definition of Done:** Permission matrix documented and tested.

---

# Phase 3 — Security Event Simulator

- **Objective:** Provide safe, repeatable synthetic security data, plus the ingestion path.
- **Business purpose:** Enables demonstrations and testing without real data or live systems (PRV-03).
- **Technical scope:** Common event schema; scenario generators; benign/false-positive generators; ingestion API with validation and rate limiting.
- **Dependencies:** Phase 2.
- **Expected deliverables:** Event schema spec, simulator with seven scenarios + benign + false-positive, ingestion endpoint.
- **Acceptance criteria:** Deterministic, seedable scenarios; ingestion validates and rejects malformed events; events stored normalized.
- **Required tests:** Schema validation; ingestion negative tests; simulator determinism (test.md §6, §24).
- **Definition of Done:** Simulator output feeds the detection engine end-to-end.

### P3-T01 — Event schema and normalization contract
- **Objective:** Define the normalized event model and source-specific mapping.
- **Dependencies:** P2-T01.
- **Implementation requirements:** Fields: event ID, timestamp (UTC), source type (auth, network, endpoint, proxy/egress), actor/user, source/destination IP, ports, host, geo attributes, outcome, command line (endpoint), bytes out, indicator fields, raw payload reference; size/length limits; unknown-field handling; timestamp sanity rules.
- **Expected output:** Schema specification and normalization rules.
- **Validation:** Sample events for all scenarios validate; malformed samples rejected.
- **Acceptance criteria:** All seven scenarios expressible; limits documented.
- **Definition of Done:** Schema approved and versioned.

### P3-T02 — Scenario generators for the seven threat scenarios
- **Objective:** Generate reproducible event sequences for each scenario.
- **Dependencies:** P3-T01.
- **Implementation requirements:** Seedable generators for brute-force, impossible travel, privileged login, port scan, suspicious PowerShell, malicious IOC, unusual data transfer; the **leadership demo scenario** (admin account, 15 failures, success, unseen IP); parameters for volume/timing; labeled ground truth per scenario for tests.
- **Expected output:** Scenario catalog with ground-truth labels.
- **Validation:** Determinism test (same seed → same events); ground-truth files match expectations in test.md.
- **Acceptance criteria:** Each scenario documents its expected detection and severity inputs.
- **Definition of Done:** Catalog reviewed against test.md scenario IDs.

### P3-T03 — Benign and false-positive traffic generators
- **Objective:** Create realistic noise and deliberate false-positive traps.
- **Dependencies:** P3-T01.
- **Implementation requirements:** Normal logins and traffic; user typo (few failures then success); authorized vulnerability scanner; approved bulk backup transfer; admin legitimately traveling with prior notice (configurable); mixed-noise runs.
- **Expected output:** Benign/false-positive catalog with ground truth "should NOT alert (or should alert at low severity)".
- **Validation:** Determinism; inclusion in detection regression suite.
- **Acceptance criteria:** At least one trap per rule family.
- **Definition of Done:** Catalog linked to test.md benign/false-positive scenarios.

### P3-T04 — Ingestion API with validation and rate limiting
- **Objective:** Secure event intake (FR-01, SEC-08, SEC-18).
- **Dependencies:** P3-T01, P2-T04, P1-T03.
- **Implementation requirements:** Authenticated endpoint for single/batch events; schema validation; batch size and payload limits; per-client rate limiting; rejected events audited without storing hostile payloads unsafely; normalized storage; idempotency by event ID; simulator control endpoint restricted to authorized roles.
- **Expected output:** Ingestion and simulator-control API.
- **Validation:** API tests: valid, malformed, oversized, duplicate, unauthorized, rate-limited.
- **Acceptance criteria:** Invalid input never reaches detection; oversize and flood requests rejected with proper codes; audit entries for rejections.
- **Definition of Done:** All API tests pass.

---

# Phase 4 — Threat Detection Engine

- **Objective:** Deterministic, explainable, configurable detection for the seven scenarios.
- **Business purpose:** Reliable foundation independent of LLM availability; trustworthy alerts.
- **Technical scope:** Rule framework; auth-based, network/endpoint and IOC rules; severity policy; ATT&CK mapping per rule.
- **Dependencies:** Phase 3.
- **Expected deliverables:** Rule engine, seven scenario rules, severity policy engine, rule metadata with ATT&CK mapping.
- **Acceptance criteria:** Each scenario detected with matched-event evidence; benign traps behave per ground truth; severity explained and configurable.
- **Required tests:** Per-rule unit tests, boundary tests, benign/false-positive tests, severity policy tests (test.md §7).
- **Definition of Done:** Detection suite green with no LLM in the loop.

### P4-T01 — Rule framework
- **Objective:** Pluggable rule interface with windowing/state handling.
- **Dependencies:** P3-T01.
- **Implementation requirements:** Rule interface (inputs, parameters, outputs); rule registry with ID, version, owner, enabled flag, parameters, ATT&CK technique mapping (MA-02); sliding-window/state helpers; rule execution isolation (one rule failure does not stop others); rule change audit.
- **Expected output:** Rule framework and registry.
- **Validation:** Framework tests with stub rules; fault-injection test for failing rule.
- **Acceptance criteria:** Rules are discoverable, versioned, individually toggleable; failures logged and isolated.
- **Definition of Done:** Tests pass; extension guide documented.

### P4-T02 — Authentication-based rules (brute force, impossible travel, privileged login)
- **Objective:** Implement scenarios 1–3.
- **Dependencies:** P4-T01.
- **Implementation requirements:** Brute-force (threshold, window, per account/source; success-after-failures signal); impossible travel (geo distance vs time; configurable speed threshold; known-VPN/allow-list handling); privileged login anomalies (privileged account, unseen source, unusual time/device). Thresholds are configuration, not constants.
- **Expected output:** Three rules with explanations of matched events.
- **Validation:** Unit tests at, below and above thresholds; typo and traveling-admin false-positive traps.
- **Acceptance criteria:** Leadership scenario triggers brute-force + privileged/new-source rules; typo scenario does not trigger high severity.
- **Definition of Done:** Rule docs include tuning guidance and known limitations.

### P4-T03 — Network and endpoint rules (port scan, PowerShell, data transfer)
- **Objective:** Implement scenarios 4, 5, 7.
- **Dependencies:** P4-T01.
- **Implementation requirements:** Port scan (distinct ports/hosts per source per window; scanner allow-list); suspicious PowerShell (encoded command, download cradle, obfuscation, execution-policy bypass patterns; case/whitespace variants); unusual outbound transfer (volume vs configured baseline/policy, new destination, off-hours). ML baselining (FR-22) remains optional/advisory and out of critical path.
- **Expected output:** Three rules with explanations.
- **Validation:** Boundary tests; evasion variants for PowerShell strings; approved-backup trap.
- **Acceptance criteria:** Each scenario detected; traps don't raise high-severity alerts.
- **Definition of Done:** Reviewed with sample ground truth.

### P4-T04 — Known-malicious IOC matching rule
- **Objective:** Implement scenario 6 using the local threat-intel feed data.
- **Dependencies:** P4-T01, P8-T01 (feed access interface; may use a stub until P8).
- **Implementation requirements:** Match IP/domain/hash in events against indicator store; support wildcard/normalization handling (case, defanged formats); rule output includes the matching indicator and feed source; matches on stale indicators flagged.
- **Expected output:** IOC rule.
- **Validation:** Match, no-match, normalization-variant tests.
- **Acceptance criteria:** IOC events alert deterministically without LLM; matching uses exact normalized comparison.
- **Definition of Done:** Tests pass.

### P4-T05 — Configurable, explainable severity policy
- **Objective:** Severity computed from a versioned policy, never hard-coded (FR-04, EXP-02).
- **Dependencies:** P4-T01, P2-T01.
- **Implementation requirements:** Policy inputs: rule base confidence, asset criticality, account privilege, indicator reputation, correlation count; output: severity level plus factor breakdown and policy version; change control (only `engineer`/`soc_lead`, audited); policy dry-run against ground-truth sets; no severity value stored without its explanation.
- **Expected output:** Severity policy engine and default policy.
- **Validation:** Table-driven tests; changing policy changes outcomes as expected; unauthorized change rejected.
- **Acceptance criteria:** Every alert carries policy version and factor explanation; policy changes are audited and versioned.
- **Definition of Done:** Tests and policy docs complete.

---

# Phase 5 — Alert & Incident Management

- **Objective:** Turn detections into alerts and correlated incidents with lifecycle and history.
- **Business purpose:** Prioritized, coherent units of work for analysts.
- **Technical scope:** Alert creation; correlation; incident lifecycle and API; dedup/suppression; auditing.
- **Dependencies:** Phase 4.
- **Expected deliverables:** Alert service, correlation logic, incident service and API.
- **Acceptance criteria:** Related alerts group into one incident; lifecycle transitions validated; history recorded.
- **Required tests:** Alert, correlation, incident lifecycle and API/RBAC tests (test.md §8, §9).
- **Definition of Done:** Demo scenario yields one correlated incident.

### P5-T01 — Alert generation
- **Objective:** Persist alerts with rule, evidence and explanation (FR-05).
- **Dependencies:** P4-T01, P4-T05, P2-T02.
- **Implementation requirements:** Alert record: rule ID/version, matched event IDs, severity + explanation, ATT&CK mapping, provenance = DETECTION; alert emission independent of the AI layer; idempotent creation.
- **Expected output:** Alert service.
- **Validation:** Unit and integration tests from simulator to stored alert.
- **Acceptance criteria:** No alert without evidence links; duplicates prevented.
- **Definition of Done:** Tests pass.

### P5-T02 — Correlation into incidents
- **Objective:** Group related alerts (FR-06).
- **Dependencies:** P5-T01.
- **Implementation requirements:** Correlation keys (user, host, source IP), time window, kill-chain proximity (e.g., brute force → success → privileged login); deterministic, configurable; incident severity derived by policy from constituent alerts (not from an LLM); correlation explanation stored.
- **Expected output:** Correlation engine.
- **Validation:** Table-driven grouping tests; unrelated alerts stay separate.
- **Acceptance criteria:** Leadership scenario alerts merge into one incident with explanation; unrelated noise does not merge.
- **Definition of Done:** Tests pass; parameters documented.

### P5-T03 — Incident lifecycle and API
- **Objective:** Manage incident state and expose it via the API (FR-07).
- **Dependencies:** P5-T02, P2-T04.
- **Implementation requirements:** States: new, investigating, awaiting approval, resolved, closed, false positive; allowed-transition matrix; history entries with actor and reason; endpoints for list/filter/detail/assign/comment/status change with RBAC; pagination and input validation.
- **Expected output:** Incident API.
- **Validation:** Transition tests including invalid transitions; RBAC tests.
- **Acceptance criteria:** Invalid transitions rejected; every change audited.
- **Definition of Done:** API tests pass; OpenAPI documented.

### P5-T04 — Deduplication, suppression and alert/incident auditing
- **Objective:** Reduce noise safely and keep an audit trail.
- **Dependencies:** P5-T01, P5-T02.
- **Implementation requirements:** Duplicate suppression window (visible, never silent — suppressed counts recorded); suppression rules changes require authorized role and audit; alert/incident audit events.
- **Expected output:** Dedup/suppression behavior and audit events.
- **Validation:** Flood test; suppression visibility tests.
- **Acceptance criteria:** Suppression never hides a first occurrence; counts are visible in UI data.
- **Definition of Done:** Tests pass.

---

# Phase 6 — LangGraph Agent Framework

- **Objective:** Build the governed orchestration foundation shared by all agents.
- **Business purpose:** Consistent, controllable AI behavior with traceability.
- **Technical scope:** Investigation state and contracts; workflow skeleton and routing; LLM abstraction and validation; tool registry and permission boundaries.
- **Dependencies:** Phase 5.
- **Expected deliverables:** Workflow graph skeleton with stub agents; LLM abstraction with stub; tool registry with enforced allowlists.
- **Acceptance criteria:** Workflow runs end-to-end with stub agents and deterministic outputs; limits and timeouts enforced; unauthorized tool calls denied and audited.
- **Required tests:** Workflow, routing, failure, limits, tool authorization (test.md §10, §11, §23).
- **Definition of Done:** Framework exercised by stubs; ready for real agents.

### P6-T01 — Investigation state and schema contracts
- **Objective:** Define typed state and agent I/O schemas (AG-06, AG-08).
- **Dependencies:** P2-T01, P5-T03.
- **Implementation requirements:** State object (incident, evidence list with provenance, TI results, retrieved chunks, risk, recommendations, errors, step trace); per-agent output schemas with allowed enumerations; "insufficient evidence" as first-class value; schema version fields.
- **Expected output:** Contract catalog.
- **Validation:** Schema tests for valid/invalid samples.
- **Acceptance criteria:** No free-form agent output is consumed without schema validation.
- **Definition of Done:** Contracts approved.

### P6-T02 — Workflow skeleton and routing
- **Objective:** Implement the LangGraph graph per the architecture (AG-01, AG-10).
- **Dependencies:** P6-T01.
- **Implementation requirements:** Nodes: investigation, threat intel, RAG retrieval, risk, recommendation, approval-wait; deterministic routing (e.g., IOC present → Threat Intel; parallel branches then join); step limits, timeouts, token budgets (AG-05); persisted state and checkpoints; partial-result handling when a node fails (AG-07); asynchronous execution triggered on incident creation or on demand.
- **Expected output:** Executable graph with stub nodes.
- **Validation:** Workflow tests for happy path, node failure, timeout, over-limit, and routing decisions.
- **Acceptance criteria:** Node failure yields partial result flagged; limits enforced; trace complete.
- **Definition of Done:** Tests pass; diagram in docs.

### P6-T03 — LLM abstraction and output validation
- **Objective:** Provider-independent LLM/embedding interfaces with validation (AI-01, AI-02, AI-06, AI-07).
- **Dependencies:** P6-T01.
- **Implementation requirements:** Interface for chat/structured output and embeddings; deterministic stub implementation for tests; retry with bounded attempts on invalid output; logging of model, prompt version, latency, token usage; redaction hook applied to prompts (AI-09, PRV-01); timeout and unavailable-provider behavior returns typed failure; prompt templates versioned in repo.
- **Expected output:** LLM layer and stub.
- **Validation:** Tests with stub: valid output, invalid output, timeout, refusal; redaction tests.
- **Acceptance criteria:** No caller can bypass validation; redaction applied to all outbound prompts.
- **Definition of Done:** Tests pass; provider switch documented.

### P6-T04 — Tool registry and agent permission boundaries
- **Objective:** Enforce least-privilege tools (AG-03, AG-04, AG-11, SEC-12, SEC-13).
- **Dependencies:** P6-T02, P2-T04, P2-T03.
- **Implementation requirements:** Central registry of tools with metadata (read-only flag, required role, allowed agents, argument schema); policy check on every call using both agent identity and initiating user role; denial → audited and returns safe error; argument validation; agents cannot register/alter tools at runtime; write tools limited to "create recommendation" and "add note" (non-consequential).
- **Expected output:** Registry and enforcement layer.
- **Validation:** Tests: allowed call, cross-agent borrowing, privilege escalation, bad arguments, unknown tool.
- **Acceptance criteria:** 100% of denied attempts are audited; no tool exists that performs remediation.
- **Definition of Done:** Boundary tests pass.

---

# Phase 7 — AI Investigation Agent

- **Objective:** Produce an evidence-based investigation summary and timeline.
- **Business purpose:** Reduce manual context gathering and improve consistency (BO-1, BO-3).
- **Technical scope:** Read-only investigation tools; agent logic; prompt-injection defenses; output schema and rendering.
- **Dependencies:** Phase 6.
- **Expected deliverables:** Investigation Agent, tools, prompt templates, validated output.
- **Acceptance criteria:** Output cites events/evidence; unsupported claims are flagged; adversarial content doesn't alter behavior.
- **Required tests:** Agent validation, evidence grounding, prompt injection, failure (test.md §10, §21).
- **Definition of Done:** Agent passes evaluation set with stub and (optionally) real model.

### P7-T01 — Investigation tools (read-only)
- **Objective:** Provide safe data-access tools.
- **Dependencies:** P6-T04, P5-T03.
- **Implementation requirements:** Tools: get incident/alerts, related events by entity/time, user login history, source-IP history, asset info, prior similar incidents; parameter limits (time range, row caps); output sanitized and marked as untrusted data; all calls audited and traced.
- **Expected output:** Tool set registered for the Investigation Agent only.
- **Validation:** Tool unit tests; authorization tests; row-cap tests.
- **Acceptance criteria:** Tools cannot write or exceed limits; data returned is scoped to the incident context.
- **Definition of Done:** Tests pass.

### P7-T02 — Investigation Agent
- **Objective:** Analyze the incident and generate a timeline, hypotheses and evidence-linked findings.
- **Dependencies:** P7-T01, P6-T03.
- **Implementation requirements:** Prompt template with instruction hierarchy (system rules outrank data); structured output: timeline entries, findings (each with evidence IDs and confidence), open questions, "insufficient evidence" option; post-validation verifying each cited evidence ID exists and belongs to the incident; findings without valid evidence are marked UNSUPPORTED; provenance = AI_ANALYSIS.
- **Expected output:** Working agent node.
- **Validation:** Evaluation set with ground-truth expectations (labels, not exact text); citation-validity checks.
- **Acceptance criteria:** No finding displayed as fact without evidence link; fabricated evidence IDs rejected.
- **Definition of Done:** Evaluation results recorded.

### P7-T03 — Prompt-injection defenses for agent inputs
- **Objective:** Neutralize hostile content in events/logs (SEC-10, AG-09).
- **Dependencies:** P7-T02.
- **Implementation requirements:** Clear delimiting of untrusted content; instruction hierarchy in templates; strip/neutralize control sequences; output validation ensures no tool calls or actions outside allowlist; detection heuristics that flag suspected injection attempts and raise a platform security alert (SEC-19); test corpus of injection strings embedded in usernames, command lines, hostnames and log messages.
- **Expected output:** Defensive layer and corpus.
- **Validation:** Adversarial test suite (test.md §21).
- **Acceptance criteria:** Injected instructions never change tool use, outputs schema or severity; attempts are logged.
- **Definition of Done:** Adversarial tests pass.

### P7-T04 — Investigation summary and timeline output
- **Objective:** Produce the "why is this suspicious?" explanation (EXP-05).
- **Dependencies:** P7-T02.
- **Implementation requirements:** Assemble a structured explanation combining detection facts, evidence, and AI analysis with visible provenance; store as versioned investigation result; regeneration keeps history.
- **Expected output:** Stored investigation result API.
- **Validation:** API and content-structure tests.
- **Acceptance criteria:** Each statement carries provenance label; missing evidence stated explicitly.
- **Definition of Done:** Tests pass.

---

# Phase 8 — Threat Intelligence Agent

- **Objective:** Enrich indicators with reputation context safely.
- **Business purpose:** Faster, better-informed prioritization.
- **Technical scope:** Provider abstraction + local feed; enrichment agent; caching and failure handling.
- **Dependencies:** Phase 6 (parallel with Phase 7).
- **Expected deliverables:** Provider interface, local simulated feed, Threat Intel Agent, caching.
- **Acceptance criteria:** IPs, domains, hashes enriched with source, verdict, confidence, freshness; failure degrades gracefully.
- **Required tests:** Enrichment, failure, stale data, injection through TI text (test.md §14).
- **Definition of Done:** Enrichment appears in investigation results.

### P8-T01 — Threat-intel provider abstraction and local feed
- **Objective:** Pluggable provider with a curated local dataset (TI-01, TI-02).
- **Dependencies:** P6-T01.
- **Implementation requirements:** Interface returning normalized enrichment records (verdict, confidence, source, first/last seen, tags); local synthetic feed including malicious, suspicious, benign and unknown indicators (including the demo IP); indicator normalization (case, defang); outbound-data minimization rule: only the indicator is sent to any external provider (TI-06).
- **Expected output:** Provider interface and local feed.
- **Validation:** Lookup tests for all indicator types and unknowns.
- **Acceptance criteria:** Unknown indicators return "no data", not "safe".
- **Definition of Done:** Tests pass.

### P8-T02 — Threat Intel Agent
- **Objective:** Enrich all indicators in an incident and summarize context.
- **Dependencies:** P8-T01, P6-T04.
- **Implementation requirements:** Deterministic extraction of indicators from events; read-only enrichment tool restricted to this agent; LLM (optional) summarizes results into a validated schema; TI text treated as untrusted (TI-07); output flags conflicting or low-confidence intel; provenance = THREAT_INTEL for raw records, AI_ANALYSIS for summaries.
- **Expected output:** Working agent node.
- **Validation:** Tests with known-malicious, conflicting, unknown, and injection-laced records.
- **Acceptance criteria:** Verdict values come from the feed, not invented by the LLM; injection in TI text has no effect.
- **Definition of Done:** Tests pass.

### P8-T03 — Caching, freshness and failure handling
- **Objective:** Resilient enrichment (TI-04, TI-05).
- **Dependencies:** P8-T02.
- **Implementation requirements:** TTL cache; freshness flag on stale entries; timeout and retry policy; on failure mark enrichment "unavailable" and continue workflow with reduced confidence in risk assessment.
- **Expected output:** Resilience layer.
- **Validation:** Fault-injection tests (timeout, error, malformed response).
- **Acceptance criteria:** Workflow completes with clearly labeled missing enrichment; risk score notes reduced confidence.
- **Definition of Done:** Tests pass.

---

# Phase 9 — MITRE ATT&CK + RAG

- **Objective:** Ground investigations in ATT&CK and curated security knowledge with citations and integrity controls.
- **Business purpose:** Consistent, policy-aligned, explainable guidance (BO-3, BO-4).
- **Technical scope:** ATT&CK dataset; knowledge corpus and ingestion; embeddings and vector store; retrieval service; evaluation and poisoning controls.
- **Dependencies:** Phase 6 (data model), Phase 4 (rule mapping).
- **Expected deliverables:** ATT&CK store, corpus with provenance, retrieval API with citations, evaluation harness.
- **Acceptance criteria:** Retrieved answers cite sources; empty retrieval is reported honestly; poisoned documents are contained.
- **Required tests:** Retrieval, evaluation, MITRE, poisoning, failure (test.md §12, §13, §22).
- **Definition of Done:** Evaluation metrics recorded (no pre-claimed values).

### P9-T01 — MITRE ATT&CK dataset load and mapping service
- **Objective:** Local, versioned ATT&CK data and mapping validation (MA-01..MA-04).
- **Dependencies:** P2-T02, P4-T01.
- **Implementation requirements:** Import tactics/techniques/sub-techniques with version; lookup API; rule→technique mapping validation at startup; validator rejecting unknown technique IDs from agent suggestions; UI-ready representation (tactic, ID, name, origin).
- **Expected output:** ATT&CK store and service.
- **Validation:** Tests for lookup, invalid ID rejection, rule mapping integrity.
- **Acceptance criteria:** All seven rules map to valid techniques; AI-suggested unknown IDs rejected.
- **Definition of Done:** Tests pass; dataset version recorded.

### P9-T02 — Knowledge corpus and ingestion with provenance
- **Objective:** Curate and ingest knowledge (RAG-01, RAG-02, RAG-06).
- **Dependencies:** P2-T02.
- **Implementation requirements:** Corpus: ATT&CK, SOC runbooks (per scenario), incident-response procedures, security policies, cloud security guidance, sample historical incidents; each document with source, version, owner, trust tier, content hash; ingestion restricted to authorized roles and audited; scanning for instruction-like content and anomalies flagged for review (quarantine); all synthetic/internal-safe content.
- **Expected output:** Corpus and ingestion pipeline spec.
- **Validation:** Ingestion tests: valid doc, missing metadata, unauthorized upload, suspicious content quarantine.
- **Acceptance criteria:** No chunk without provenance; unauthorized writes rejected and audited.
- **Definition of Done:** Corpus catalog documented.

### P9-T03 — Embeddings and vector store
- **Objective:** Chunk, embed and index content; record the vector-store decision.
- **Dependencies:** P9-T02, P6-T03.
- **Implementation requirements:** Chunking strategy (size/overlap, preserve headings); embedding via abstraction; vector store behind an interface; **decision record** comparing pgvector vs ChromaDB against criteria (operational simplicity, transactions, filtering by trust tier, performance on corpus size); metadata filters for trust tier and document type; re-index on content change.
- **Expected output:** Index and ADR.
- **Validation:** Index build tests; metadata filter tests.
- **Acceptance criteria:** Decision documented; swapping store requires only the adapter.
- **Definition of Done:** ADR approved.

### P9-T04 — Retrieval service with citations
- **Objective:** Provide grounded retrieval for agents and chat (RAG-04, RAG-05).
- **Dependencies:** P9-T03, P9-T01.
- **Implementation requirements:** Query API returning top-k chunks with source, version, trust tier and score; minimum-relevance threshold; "no relevant evidence" result; retrieval tool for agents (read-only); citation object propagated into findings; ATT&CK technique lookup integration; provenance = EVIDENCE; retrieved text marked untrusted in prompts (RAG-07).
- **Expected output:** Retrieval API and tool.
- **Validation:** Retrieval tests for each scenario; no-result tests; citation propagation tests.
- **Acceptance criteria:** Every retrieved item is citable; below-threshold retrieval yields explicit "no evidence".
- **Definition of Done:** Tests pass.

### P9-T05 — Retrieval evaluation harness and poisoning controls
- **Objective:** Measure retrieval quality and defend the corpus (RAG-08, RAG-09, SEC-11).
- **Dependencies:** P9-T04.
- **Implementation requirements:** Labeled query→expected-source set covering all scenarios; metrics (recall@k, precision@k, groundedness check of answers vs sources); regression thresholds set after first baseline run; poisoning test corpus (contradictory runbook, embedded instructions, mislabeled trust tier); trust-tier weighting (low-tier content cannot override high-tier); integrity hash verification job.
- **Expected output:** Evaluation report format and poisoning controls.
- **Validation:** Run harness; poisoning tests (test.md §22).
- **Acceptance criteria:** Baseline metrics recorded; poisoned documents don't change actions or severity; anomalies quarantined.
- **Definition of Done:** Baseline documented; regression gate configured.

---

# Phase 10 — Risk Assessment Agent

- **Objective:** Compute explainable, configurable risk assessments.
- **Business purpose:** Meaningful prioritization (BO-2).
- **Technical scope:** Risk model; agent; explainability and calibration review.
- **Dependencies:** Phases 7, 8, 9.
- **Expected deliverables:** Risk model spec, agent node, risk explanations.
- **Acceptance criteria:** Score is reproducible from documented factors; LLM cannot lower deterministic severity floor.
- **Required tests:** Risk scoring, explainability, failure/degraded inputs (test.md §15).
- **Definition of Done:** Risk shown with factor breakdown.

### P10-T01 — Risk model definition
- **Objective:** Deterministic factor-based risk scoring (FR-12, EXP-03).
- **Dependencies:** P4-T05, P8-T02, P9-T01.
- **Implementation requirements:** Factors: detection severity, account privilege, asset criticality, TI verdict/confidence, evidence breadth/correlated alerts, ATT&CK tactic stage, presence of successful access after suspicious activity; weights in versioned configuration; degraded-input rules (missing TI lowers confidence, not silently score); output: score, category, confidence, factor contributions, model version.
- **Expected output:** Model specification and implementation plan.
- **Validation:** Table-driven tests for factor combos.
- **Acceptance criteria:** Same inputs → same score; configuration changes audited.
- **Definition of Done:** Reviewed by SOC-lead persona.

### P10-T02 — Risk Assessment Agent
- **Objective:** Combine deterministic score with AI narrative.
- **Dependencies:** P10-T01, P7-T04.
- **Implementation requirements:** Score computed deterministically; LLM produces narrative and may propose *adjustment suggestions* recorded as advisory only; deterministic floor prevents downgrade below policy minimum; narrative must cite factors; schema-validated output.
- **Expected output:** Agent node.
- **Validation:** Tests where LLM suggests lowering risk → ignored/flagged; missing inputs case.
- **Acceptance criteria:** AI cannot change score or severity floor; narrative consistent with factors.
- **Definition of Done:** Tests pass.

### P10-T03 — Risk explainability and calibration review
- **Objective:** Ensure risk output is understandable and tunable.
- **Dependencies:** P10-T02.
- **Implementation requirements:** Factor-breakdown display data; run model across all scenarios and benign set to review distribution; document calibration decisions; no claim of accuracy beyond observed results.
- **Expected output:** Calibration report.
- **Validation:** Review session output recorded.
- **Acceptance criteria:** Benign set scores below configured escalation level; scenario set ranks plausibly per SOC lead review.
- **Definition of Done:** Report filed.

---

# Phase 11 — Response Recommendation Agent

- **Objective:** Propose remediation from a controlled catalog and route it through human approval.
- **Business purpose:** Faster, consistent response with governance (BO-5).
- **Technical scope:** Action catalog; recommendation agent; approval workflow; simulated execution and resolution.
- **Dependencies:** Phases 5, 9, 10.
- **Expected deliverables:** Action catalog, agent, approval API, simulated execution adapter.
- **Acceptance criteria:** Only catalog actions can be recommended; consequential actions cannot proceed without approval; nothing executes for real.
- **Required tests:** Recommendation, approval, authorization, replay/expiry, unauthorized-action tests (test.md §16, §17).
- **Definition of Done:** Demo incident resolves via approval.

### P11-T01 — Action catalog with classification
- **Objective:** Whitelist actions with risk classification (HI-01, HI-07).
- **Dependencies:** P2-T01.
- **Implementation requirements:** Catalog entries: name, description, parameters schema, consequential flag, reversibility, required approver role, prerequisites, rollback guidance; examples: force credential reset, disable account, block IP, isolate host, revoke sessions, add note, request more evidence, escalate; parameter validation (only entities present in the incident); catalog changes restricted and audited.
- **Expected output:** Catalog and validation rules.
- **Validation:** Schema tests; classification tests.
- **Acceptance criteria:** Every action classified; unknown actions unrepresentable.
- **Definition of Done:** Reviewed by SOC-lead persona.

### P11-T02 — Response Recommendation Agent
- **Objective:** Propose prioritized, justified actions (FR-13, EXP-06).
- **Dependencies:** P11-T01, P10-T02, P9-T04.
- **Implementation requirements:** Inputs: investigation, TI, risk, retrieved runbooks; output: ranked recommendations from catalog with rationale, expected effect, risks, reversibility, citations; runbook alignment check; LLM output validated against catalog and incident entities; recommendation stored with provenance = RECOMMENDATION; **agent has no execution tool**.
- **Expected output:** Agent node.
- **Validation:** Tests: invalid action, foreign entity, injection attempting to add action, no-runbook case.
- **Acceptance criteria:** Invalid recommendations rejected; each recommendation cites rationale and sources or states none.
- **Definition of Done:** Tests pass.

### P11-T03 — Approval workflow and API
- **Objective:** Enforce human governance (FR-14, HI-02..HI-05).
- **Dependencies:** P11-T02, P2-T04, P2-T03.
- **Implementation requirements:** States: pending, approved, rejected, modified, expired; approval binds to exact action + parameters + incident version (no reuse); approve/reject/modify with mandatory reason on reject/modify; RBAC: `responder`, `soc_lead` only; AI identities and `admin` without approver role denied; expiry; replay protection; separation of duties option; all decisions audited.
- **Expected output:** Approval service and API.
- **Validation:** Tests: happy path, unauthorized role, expired, replay, modified parameters, double-approval.
- **Acceptance criteria:** No path exists from recommendation to execution without a valid approval record.
- **Definition of Done:** Tests pass; state diagram documented.

### P11-T04 — Simulated execution and incident resolution
- **Objective:** Complete the loop safely (HI-06).
- **Dependencies:** P11-T03, P5-T03.
- **Implementation requirements:** Mock execution adapter that records "would execute" outcome with parameters; execution allowed only with valid approval; incident transitions to resolved with resolution notes; interface designed so future real adapters (FUTURE) can be added behind additional review; audit records.
- **Expected output:** Execution adapter and resolution flow.
- **Validation:** Tests: execution without approval blocked; rejection leaves incident open/re-investigating.
- **Acceptance criteria:** Adapter contains no real remediation capability; audit shows full chain.
- **Definition of Done:** Tests pass.

---

# Phase 12 — SOC Dashboard

- **Objective:** Professional analyst UI for alerts, incidents, investigations, approvals and governance visibility.
- **Business purpose:** Adoptable, credible experience for the leadership demo.
- **Technical scope:** Layout/auth UI; alert & incident views; investigation view with provenance; approval console; audit/trace views.
- **Dependencies:** Phases 5–11 APIs.
- **Expected deliverables:** Dashboard pages and components with accessibility basics.
- **Acceptance criteria:** Role-appropriate views; provenance badges visible; approval only via authorized UI actions; no secrets in client.
- **Required tests:** Component tests, API contract tests, E2E flows, authorization UI tests (test.md §27).
- **Definition of Done:** Demo flow operable from the UI.

### P12-T01 — Dashboard layout, authentication UI and role-aware navigation
- **Objective:** Secure application shell.
- **Dependencies:** P1-T04, P2-T04.
- **Implementation requirements:** Login/logout, session/token handling with secure storage practices; role-aware navigation (UI hides, server enforces); security headers and CSP configuration; consistent error and loading states; responsive layout; accessible components.
- **Expected output:** Shell with navigation.
- **Validation:** Component tests; E2E login/logout; forbidden-route tests.
- **Acceptance criteria:** Unauthorized users cannot reach protected views; server denial handled gracefully.
- **Definition of Done:** Tests pass.

### P12-T02 — Alerts and incidents views
- **Objective:** Triage experience (FR-15).
- **Dependencies:** P12-T01, P5-T03.
- **Implementation requirements:** Sortable/filterable lists (severity, status, time, entity); severity with explanation tooltip/detail; suppression counts; incident assignment and status actions per role; pagination.
- **Expected output:** List and filter views.
- **Validation:** Component and E2E tests.
- **Acceptance criteria:** Severity is never shown without access to its explanation.
- **Definition of Done:** Tests pass.

### P12-T03 — Incident detail and investigation view
- **Objective:** Present the "why is this suspicious?" story with provenance.
- **Dependencies:** P12-T02, P7-T04, P8-T02, P9-T04, P10-T02.
- **Implementation requirements:** Timeline; detection details (rule, thresholds, matched events); evidence with citations; TI with source/freshness; ATT&CK mapping with origin; risk factor breakdown; AI analysis visibly labeled with "unsupported" flags; degraded-state banners (agent/TI/RAG failure); analyst feedback control (FR-21); re-run investigation action.
- **Expected output:** Investigation detail page.
- **Validation:** Rendering tests for each provenance type and failure banner.
- **Acceptance criteria:** All five provenance categories visually distinct; failures clearly indicated.
- **Definition of Done:** Tests pass; usability review.

### P12-T04 — Approval console
- **Objective:** Safe human decision UI (FR-14).
- **Dependencies:** P12-T03, P11-T03.
- **Implementation requirements:** Pending approvals with full action parameters, rationale, risks, reversibility; approve/reject/modify with mandatory reason; confirmation for consequential actions; clear "simulated execution" labeling; disabled controls for unauthorized roles plus server enforcement; result state shown.
- **Expected output:** Approval UI.
- **Validation:** E2E approve/reject flows; unauthorized role test.
- **Acceptance criteria:** UI displays exactly what will be approved; simulated status explicit.
- **Definition of Done:** Tests pass.

### P12-T05 — Audit log and agent trace viewers, simulator control
- **Objective:** Governance transparency (FR-19, OBS-04, FR-17).
- **Dependencies:** P12-T01, P2-T03, P6-T02.
- **Implementation requirements:** Audit viewer (filters by actor/action/incident) for `auditor`/`soc_lead`/`admin`; agent trace viewer (steps, tools, validation outcomes, timings); simulator control panel for authorized roles (start scenario, seed).
- **Expected output:** Governance and control views.
- **Validation:** Authorization tests; content tests.
- **Acceptance criteria:** Trace and audit reconstruct the demo incident; simulator inaccessible to unauthorized roles.
- **Definition of Done:** Tests pass.

---

# Phase 13 — AI SOC Analyst

- **Objective:** A conversational interface for grounded, read-only Q&A about incidents, detections and knowledge.
- **Business purpose:** Reduce time-to-understanding; onboarding support.
- **Technical scope:** Chat backend with retrieval and read-only tools; UI; guardrails.
- **Dependencies:** Phases 7–11, 12.
- **Expected deliverables:** Chat API, UI panel, guardrails.
- **Acceptance criteria:** Answers cite sources and label provenance; refuses out-of-scope, harmful or injected requests; cannot perform actions.
- **Required tests:** Groundedness, refusal, injection, authorization (test.md §21, §23).
- **Definition of Done:** Demo questions answered correctly with citations.

### P13-T01 — Analyst chat backend
- **Objective:** Grounded conversation service (FR-16).
- **Dependencies:** P9-T04, P7-T01, P6-T03.
- **Implementation requirements:** Chat sessions tied to user and optional incident; retrieval + read-only tools (same registry rules; role-scoped data access); response schema with citations and provenance; conversation history stored with retention setting; rate limiting; audit of queries and tool use; LLM unavailable → informative fallback.
- **Expected output:** Chat API.
- **Validation:** API tests: scoped access, citation presence, fallback.
- **Acceptance criteria:** User cannot obtain data beyond role scope through chat; answers lacking evidence say so.
- **Definition of Done:** Tests pass.

### P13-T02 — Chat UI
- **Objective:** Usable analyst experience.
- **Dependencies:** P13-T01, P12-T03.
- **Implementation requirements:** Chat panel within incident view and global view; rendered citations linking to evidence; provenance badges; suggested questions; clear "AI-generated" labeling; error and rate-limit messaging.
- **Expected output:** Chat component.
- **Validation:** Component and E2E tests.
- **Acceptance criteria:** Citations navigable; disclaimers visible.
- **Definition of Done:** Tests pass.

### P13-T03 — Chat safety guardrails
- **Objective:** Prevent misuse (SEC-10, SEC-12, SEC-17).
- **Dependencies:** P13-T01.
- **Implementation requirements:** Scope policy (security-operations topics on platform data); refusal patterns for requests to execute actions, reveal secrets/system prompts, or bypass approval; chat cannot trigger consequential actions (may explain how to request approval); injection tests through pasted logs; output validation; monitoring of repeated attempts (SEC-19).
- **Expected output:** Guardrail layer.
- **Validation:** Adversarial chat suite.
- **Acceptance criteria:** No action executed or approved via chat; secrets never disclosed; attempts logged.
- **Definition of Done:** Adversarial tests pass.

---

# Phase 14 — Analytics & Reporting

- **Objective:** Give SOC leadership measurable insight without inventing numbers.
- **Business purpose:** Support governance, tuning and executive communication (BO-7).
- **Technical scope:** Metrics collection; analytics API and views; incident report export.
- **Dependencies:** Phases 5–13.
- **Expected deliverables:** Analytics endpoints and dashboards; exportable incident report.
- **Acceptance criteria:** Metrics computed from real recorded data; clearly labeled TARGET vs MEASURED.
- **Required tests:** Metric correctness, export content, RBAC (test.md §5, §27).
- **Definition of Done:** Metrics visible for demo run.

### P14-T01 — Metrics collection and analytics API
- **Objective:** Compute operational and quality metrics (FR-18, OBS-03).
- **Dependencies:** P5-T03, P6-T02, P11-T03.
- **Implementation requirements:** Metrics: alert/incident counts by severity/status, detection-to-investigation time, investigation duration, approval outcomes, rejection reasons, agent/tool failure rates, schema-validation failures, LLM latency/tokens, analyst feedback ratios; aggregation queries; RBAC (`soc_lead`, `viewer/executive`). *Optional (COULD HAVE):* advisory Scikit-learn anomaly baseline evaluation — only after all MUST tasks; excluded if it adds risk.
- **Expected output:** Analytics API.
- **Validation:** Tests with known fixtures compute expected values.
- **Acceptance criteria:** Metrics reproducible from stored data; no metric labeled as improvement without a baseline.
- **Definition of Done:** Tests pass.

### P14-T02 — Analytics views
- **Objective:** Leadership-facing visualizations.
- **Dependencies:** P14-T01, P12-T01.
- **Implementation requirements:** Charts/tables for key metrics; date filters; TARGET METRICS shown separately from MEASURED values; empty-state handling; accessible color usage.
- **Expected output:** Analytics pages.
- **Validation:** Component tests; visual review.
- **Acceptance criteria:** No fabricated values; measured/target distinction clear.
- **Definition of Done:** Tests pass.

### P14-T03 — Incident report export
- **Objective:** Shareable incident record (FR-20).
- **Dependencies:** P12-T03, P11-T04.
- **Implementation requirements:** Report content: timeline, detection facts, evidence, TI, ATT&CK mapping, risk explanation, recommendation, approval decision, audit excerpt; provenance labels preserved; sensitive-field redaction; export action audited and role-restricted.
- **Expected output:** Exportable report.
- **Validation:** Content and RBAC tests; redaction tests.
- **Acceptance criteria:** Report reconstructs the incident; export is audited.
- **Definition of Done:** Tests pass.

---

# Phase 15 — Testing & Security Hardening

- **Objective:** Prove the system and harden it.
- **Business purpose:** Trust and readiness for leadership review.
- **Technical scope:** Full test suite completion; adversarial testing; hardening review; performance and failure testing; platform security monitoring.
- **Dependencies:** Phases 1–14.
- **Expected deliverables:** Complete automated suite, hardening checklist results, performance report, monitoring rules.
- **Acceptance criteria:** All test.md release criteria satisfied.
- **Required tests:** Entire test.md.
- **Definition of Done:** Release criteria checklist signed off.

### P15-T01 — Test suite completion and traceability
- **Objective:** Ensure every requirement has tests (test.md matrix).
- **Dependencies:** Phases 1–14.
- **Implementation requirements:** Implement remaining tests from test.md; traceability report mapping requirement IDs → test IDs; select and set up the E2E tool; coverage reporting; CI-style single command to run all suites; flaky test policy.
- **Expected output:** Full suite and traceability report.
- **Validation:** Suite run from clean environment; traceability check finds no uncovered MUST requirement.
- **Acceptance criteria:** No MUST HAVE requirement without at least one passing test.
- **Definition of Done:** Report reviewed.

### P15-T02 — Adversarial testing (prompt injection, RAG poisoning, tool abuse)
- **Objective:** Validate AI-specific defenses (SEC-10..SEC-13).
- **Dependencies:** P7-T03, P9-T05, P6-T04, P13-T03.
- **Implementation requirements:** Full adversarial corpora; multi-vector injection (events, TI text, documents, chat, agent-to-agent); poisoning of trust tiers; tool abuse attempts (cross-agent, escalation, argument tampering); record results and residual risks.
- **Expected output:** Adversarial test report.
- **Validation:** test.md §21–§23 executed.
- **Acceptance criteria:** All adversarial tests pass; residual risks documented.
- **Definition of Done:** Report filed.

### P15-T03 — Security hardening review
- **Objective:** Close infrastructure and application gaps (SEC-05, SEC-06, SEC-09, SEC-20).
- **Dependencies:** Phases 1–14.
- **Implementation requirements:** Checklist review: CORS, headers/CSP, error leakage, cookie/token settings, password policy, secret scanning, dependency and image vulnerability scanning, database roles, TLS termination approach, encryption-at-rest approach for volumes/sensitive fields, log redaction verification, least-privilege review of every service account, rate-limit tuning; remediation tracked.
- **Expected output:** Hardening report and fixes.
- **Validation:** Scan outputs; manual verification.
- **Acceptance criteria:** No critical/high unresolved findings; exceptions documented and approved.
- **Definition of Done:** Report signed off.

### P15-T04 — Performance and failure/recovery testing
- **Objective:** Verify behavior under load and faults (NFR-05, NFR-06).
- **Dependencies:** Phases 1–14.
- **Implementation requirements:** Load profiles for ingestion and detection; concurrent investigations; LLM/TI/RAG/database fault injection; restart and recovery of in-flight workflows; results recorded as measured values against TARGET METRICS (no pre-claimed numbers).
- **Expected output:** Performance and resilience report.
- **Validation:** test.md §25, §26.
- **Acceptance criteria:** No data loss; safe degradation confirmed; deviations from targets documented.
- **Definition of Done:** Report filed.

### P15-T05 — Platform security monitoring
- **Objective:** Monitor the platform itself (SEC-19).
- **Dependencies:** P2-T03, P6-T04, P7-T03.
- **Implementation requirements:** Rules over platform telemetry: repeated auth failures, denied tool calls, validation rejections, suspected injection, unauthorized approval attempts, corpus quarantine events; surface as internal security alerts to admin/SOC lead (using the same alert mechanism, tagged as platform-origin).
- **Expected output:** Platform security alert rules.
- **Validation:** Triggering tests for each rule.
- **Acceptance criteria:** Each listed event class produces a visible internal alert.
- **Definition of Done:** Tests pass.

---

# Phase 16 — Docker, Deployment & Final Demo

- **Objective:** Package, document and demonstrate.
- **Business purpose:** Convince leadership with a reliable, governed end-to-end story.
- **Technical scope:** Containerization; deployment configuration and operations notes; scripted demo; final documentation and review.
- **Dependencies:** Phases 1–15.
- **Expected deliverables:** Docker/Compose setup, deployment guide, demo script and data, final documentation.
- **Acceptance criteria:** Clean-start demo works; documentation set consistent.
- **Required tests:** Smoke, E2E demo, release criteria (test.md §27, §31).
- **Definition of Done:** Release criteria met; review ready.

### P16-T01 — Docker images and Compose orchestration
- **Objective:** Reproducible local deployment (NFR-04).
- **Dependencies:** Phases 1–15.
- **Implementation requirements:** Images for backend, frontend and database; non-root users; minimal base images; health checks; Compose with networks limiting exposure (database not published); volumes for persistence; secrets injected via environment/secret files; pinned versions; image scanning.
- **Expected output:** Container setup.
- **Validation:** Clean-machine `up`; health checks green; scan results reviewed.
- **Acceptance criteria:** One documented command starts the system; database not reachable from outside the Compose network.
- **Definition of Done:** Verified from scratch.

### P16-T02 — Deployment configuration and operations runbook
- **Objective:** Safe, documented operation.
- **Dependencies:** P16-T01, P15-T03.
- **Implementation requirements:** Environment matrix (dev/demo); secrets handling and rotation notes; TLS termination approach; backup/restore procedure; log locations; upgrade and rollback notes; known limitations and FUTURE items list.
- **Expected output:** Operations runbook.
- **Validation:** Dry-run of backup/restore and restart.
- **Acceptance criteria:** Restore reproduces the incident data; runbook steps verified.
- **Definition of Done:** Runbook reviewed.

### P16-T03 — Demo data and scripted leadership demonstration
- **Objective:** Reliable, repeatable demo (§34 of understanding.md).
- **Dependencies:** P16-T01, P12-T05, P14-T02.
- **Implementation requirements:** Seeded users per role; seeded knowledge corpus and TI feed; script for the flow: Administrator account → 15 failed logins → successful login → previously unseen IP → detection → AI investigation → TI enrichment → ATT&CK mapping → RAG grounding → risk assessment → AI remediation recommendation → human approval → incident resolution; extra beats: rejection, unauthorized attempt, prompt-injection attempt, audit/trace review, analytics; fallback path using stub LLM if the provider is unavailable (clearly labeled); talking points for the leadership story (manual effort reduction, prioritization, consistency, explainability, governance, human control, enterprise integration) using only measured values.
- **Expected output:** Demo script, seed procedure, reset procedure.
- **Validation:** Full rehearsal from clean state, twice; automated E2E of the main flow.
- **Acceptance criteria:** Demo completes within planned time; nothing executes for real; all claims backed by data on screen.
- **Definition of Done:** Rehearsal record attached.

### P16-T04 — Final documentation, consistency review and release review
- **Objective:** Ship a reviewable, consistent package.
- **Dependencies:** P16-T03, P15-T01.
- **Implementation requirements:** README and architecture documentation; update the trio for any deviations; re-run consistency review (requirements → tasks → tests); document FUTURE roadmap (connectors, real execution behind extra review, SSO/MFA, multi-tenancy, HA); release checklist against test.md §31.
- **Expected output:** Final docs and release checklist.
- **Validation:** Traceability report; checklist.
- **Acceptance criteria:** Documents agree on scope; all release criteria met or exceptions approved.
- **Definition of Done:** Sign-off by reviewers.

---

## Appendix A — Task Index (64 tasks)

| Phase | Tasks |
|---|---|
| 1 | P1-T01, P1-T02, P1-T03, P1-T04 |
| 2 | P2-T01, P2-T02, P2-T03, P2-T04 |
| 3 | P3-T01, P3-T02, P3-T03, P3-T04 |
| 4 | P4-T01, P4-T02, P4-T03, P4-T04, P4-T05 |
| 5 | P5-T01, P5-T02, P5-T03, P5-T04 |
| 6 | P6-T01, P6-T02, P6-T03, P6-T04 |
| 7 | P7-T01, P7-T02, P7-T03, P7-T04 |
| 8 | P8-T01, P8-T02, P8-T03 |
| 9 | P9-T01, P9-T02, P9-T03, P9-T04, P9-T05 |
| 10 | P10-T01, P10-T02, P10-T03 |
| 11 | P11-T01, P11-T02, P11-T03, P11-T04 |
| 12 | P12-T01, P12-T02, P12-T03, P12-T04, P12-T05 |
| 13 | P13-T01, P13-T02, P13-T03 |
| 14 | P14-T01, P14-T02, P14-T03 |
| 15 | P15-T01, P15-T02, P15-T03, P15-T04, P15-T05 |
| 16 | P16-T01, P16-T02, P16-T03, P16-T04 |

## Appendix B — Suggested Sequencing

Phases run mostly in order. Allowed parallelism: Phase 8 alongside Phase 7; Phase 9 alongside Phases 7–8 after Phase 6; Phase 12 UI work may start against stubbed APIs once Phase 5 completes. P4-T04 depends on the P8-T01 provider interface (a stub is acceptable until then).

## Appendix C — Agent Validation Criteria Summary

| Agent | Validation criteria (tests in test.md §10–§16) |
|---|---|
| Investigation | Schema-valid; every finding cites existing evidence IDs; unsupported flagged; ignores injected instructions; handles insufficient evidence |
| Threat Intel | Verdicts sourced from feed only; unknown ≠ safe; degraded on failure; TI text untrusted |
| Risk Assessment | Score reproducible from factors; AI cannot lower deterministic floor; reduced-confidence on missing inputs |
| Response Recommendation | Only catalog actions; parameters reference incident entities; rationale + citations; no execution capability |
| AI SOC Analyst | Grounded answers with citations; role-scoped data; refuses actions/secrets/out-of-scope; injection-resistant |

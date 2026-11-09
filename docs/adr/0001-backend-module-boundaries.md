# ADR-0001: Backend module boundaries and dependency direction

| Field | Value |
|---|---|
| Status | Proposed (pending the peer review against NFR-01 that plan.md P1-T01 requires) |
| Date | 2026-10-12 |
| Deciders | Project team (reviewer to be recorded on acceptance) |
| Related | plan.md P1-T01, P1-T04, P4-T04, P8-T01; understanding.md §5, §25, NFR-01, NFR-02, NFR-07; plan.md §0.2 rule 2 |

## Context

plan.md P1-T01 requires a modular layout separating API, detection, agents, RAG, threat intel, approvals and UI,
with dependency-direction rules ("detection must not import agent code") and a documented check. NFR-01 requires
detection, agents, RAG, threat intelligence and approval to be independently testable modules with defined
interfaces. Architecture Principle 1 ("deterministic first, AI second") and plan rule 2 (detection, severity,
authorization and approval never depend solely on an LLM) mean the deterministic and governance code must keep
working, and stay testable, with every AI component absent. Without enforced rules, imports drift and these
guarantees erode silently.

## Decision

The backend package `backend/app/` is split into these top-level packages, arranged in layers. A package may import
only from the packages listed for it (and from itself).

| Layer | Package | Purpose | May import |
|---|---|---|---|
| Foundation | `core` | Configuration, logging, error envelope, request middleware, application factory | `schemas` |
| Foundation | `schemas` | Pydantic request/response models for the HTTP API | `core` |
| Foundation | `db` | Database connectivity, SQLAlchemy engine, sessions, declarative Base | `core` |
| Foundation | `models` | ORM domain models (subclass `db.base.Base`) | `core`, `db` |
| Domain (deterministic) | `detection` | Event normalization, detection rules, severity policy | foundation, `threat_intel` |
| Domain (deterministic) | `threat_intel` | Threat-intel provider interface, feeds, indicator enrichment | foundation |
| Domain (AI) | `rag` | Knowledge corpus, retrieval, ATT&CK knowledge | foundation |
| Domain (governance) | `approvals` | Human approval workflow and simulated execution records | foundation |
| Domain (AI) | `agents` | LangGraph workflow, agents, LLM abstraction, tool registry | foundation, `detection`, `threat_intel`, `rag` |
| Application | `services` | Use cases that coordinate domain modules (e.g. readiness) | foundation and all domain packages |
| Application | `api` | HTTP routers; thin, delegates to `services` | `core`, `schemas`, `db`, `services` |
| Composition root | `main.py`, `core/factory.py` | Assemble the application | `core`, `schemas`, `api` |

"Foundation" means `core`, `schemas`, `db` and `models`. The UI is the separate `frontend/` application; it reaches
the backend only over HTTP, and only through `frontend/src/lib/api/client.ts` (plan.md P1-T04).

Rules the table encodes, and why:

1. **Detection never imports `agents` or `rag`** (plan.md P1-T01; deterministic first). It may import the
   `threat_intel` provider interface, because P4-T04 depends on P8-T01.
2. **Approvals never import `agents` or `rag`**: approval is a human, deterministic decision (human governance).
3. **Agents never import `approvals`**: agents propose recommendations; they cannot approve or execute.
4. **Nothing below the application layer imports `services` or `api`**: dependencies point downward only.
5. **Only the composition root imports `api`.**
6. **A new top-level package needs a rule before it can exist.** It is added to the table in this ADR and to the
   check in the same change, with a new ADR if a rule above changes.

Enforcement: `tests/test_dependency_direction.py` holds the same table as `ALLOWED_IMPORTS`, parses every module
under `backend/app/` (absolute and relative imports), and fails on any import not allowed. It also fails when a
package has no rule, when one of the critical pairs above becomes allowed, and when a frontend module other than the
API client calls `fetch`. It runs with the normal backend suite (`cd backend && pytest`) and therefore in CI.

## Alternatives considered

| Option | Pros | Cons | Why not chosen |
|---|---|---|---|
| Rules documented only, enforced by review | No code | Drift is invisible until review; reviewers miss transitive imports | P1-T01 asks for a documented check; NFR-07 asks for consistency |
| Third-party import linter (e.g. import-linter) | Mature, declarative contracts | New dev dependency for a ~100-line check | Minimal technology surface (Principle 10); the AST check is enough today |
| Separate installable packages per module | Hard boundaries | Packaging and tooling overhead far beyond MVP needs | Disproportionate for one service |
| Flat layout (no layers) | Simplest | No way to state or check "deterministic first" | Fails NFR-01 and Principle 1 |

## Consequences

- **Positive:** the deterministic and governance modules stay usable and testable without any AI component
  (NFR-02); boundary changes become explicit, reviewable decisions.
- **Negative / trade-offs:** cross-module work must be routed through `services`; a new package costs a table entry.
- **Follow-up:**
  - P9-T01 places the MITRE ATT&CK dataset. If detection needs deterministic technique lookups (MA-02), decide then
    whether that lookup lives outside `rag` (e.g. its own package) rather than relaxing rule 1, and record it in a new ADR.
  - Later tasks that need new top-level packages (for example ingestion, incidents or analytics) add them under
    rule 6.
  - On acceptance, set Status to Accepted and record the reviewer.

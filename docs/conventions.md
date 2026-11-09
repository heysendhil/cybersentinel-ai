# CyberSentinel AI — Engineering Conventions

The conventions every change follows (plan.md P1-T01; NFR-07 "typed code, documented interfaces, consistent
conventions"). They record how the existing code already works; where this file and the code disagree, fix one of
them in the same change. Detail that already lives elsewhere is linked, not repeated.

Source of truth for *what* to build: [understanding.md](../understanding.md) (requirements),
[plan.md](../plan.md) (tasks), [test.md](../test.md) (tests). plan.md §0.2's non-negotiable rules (read-only by
default, deterministic first, schema-validated LLM output, untrusted external content, audit, tests with the
feature, provenance) apply to every change and are not restated here.

## 1. Repository layout and module boundaries

| Path | Contents |
|---|---|
| `backend/app/` | FastAPI backend, one top-level package per module (purpose of each: README "Repository Layout") |
| `backend/tests/` | Backend unit tests; `backend/tests/integration/` for tests needing real services (skip when absent) |
| `frontend/` | Next.js UI; structure in [frontend/README.md](../frontend/README.md) "Structure" |
| `tests/` | Repository-level checks: layout, `.gitignore`, env example, dependency direction |
| `docs/adr/` | Architecture decision records |
| `data/` | Local synthetic data only (never real logs, indicators or personal data) |

**Dependency direction** is defined in [ADR-0001](adr/0001-backend-module-boundaries.md) and enforced by
`tests/test_dependency_direction.py` (`ALLOWED_IMPORTS`). In short: foundation (`core`, `schemas`, `db`, `models`)
→ domain modules (`detection`, `threat_intel`, `rag`, `approvals`, `agents`) → `services` → `api`, with imports
pointing only downward; detection never imports agent or RAG code; approvals and agents never import each other's
decision logic; only the composition root (`main.py`, `core/factory.py`) imports `api`. A new top-level package needs
a rule in that table (and the ADR) in the same change. Backend and frontend share no code; the frontend reaches the
backend only over HTTP through `frontend/src/lib/api/client.ts`.

Module `__init__.py` files stay empty (checked by `tests/test_project_structure.py`); module purpose belongs in
the README layout table and each module's docstrings.

## 2. Python coding standards (backend)

- **Version and tooling:** Python 3.11 (`backend/pyproject.toml`). `ruff check .` and `ruff format --check .` must
  pass (line length 120). Both run in CI.
- **Typing:** annotate every function signature and public attribute. Use built-in generics and `X | None`
  (`list[str]`, `dict[str, int]`), `collections.abc` for abstract types (`Generator`, `AsyncIterator`), `Literal`
  for closed value sets. No untyped data crossing a module boundary: use Pydantic models (`app/schemas/`) or typed
  dataclasses/ORM models.
- **Naming:** modules and packages `snake_case`; classes `PascalCase`; functions, methods and variables
  `snake_case`; constants `UPPER_SNAKE_CASE`; module-private names start with `_`. Names say what something is
  (`check_database_connection`, `RequestSizeLimitMiddleware`), not how it is built.
- **Docstrings:** every module starts with a docstring stating its purpose and any deliberate limits. Public
  functions and classes have a docstring when the name alone does not explain the contract. Comments explain *why*,
  not *what*.
- **Imports:** absolute (`from app.core.config import Settings`), grouped standard library → third party → `app`
  as in the existing modules. Respect the dependency rules in §1.
- **Configuration:** only through `Settings` in `app/core/config.py` (environment variables only; secrets as
  `SecretStr` with no default). A new setting is added to `.env.example`, to `CONFIG_ENV_VARS` in
  `backend/tests/conftest.py`, and to the README, in the same change. Details: README "Backend Development
  Environment".
- **Error handling:** raise the `AppError` subclasses in `app/core/exceptions.py`; never return exception text,
  stack traces, paths or secrets to clients. 4xx messages are written for clients; 5xx clients always get the
  generic message. Chain causes with `raise ... from cause` so they are logged, not returned. Catch the specific
  exceptions you expect; code that turns a failure into a safe result (as `check_database_connection` does with
  `psycopg.Error`) logs the cause. A broad `except Exception` only cleans up and re-raises (as `get_db` does). Details: README "Backend Development Environment" (error envelope).
- **Logging:** `logger = logging.getLogger(__name__)` per module; structured context goes in `extra={...}`. Never
  log request bodies, headers, credentials, tokens or connection strings; redaction in `app/core/logging_config.py`
  is a second layer, not a licence. Operational logs are not the security audit trail (plan.md P2-T03).
- **Database access:** through `app/db/session.py` (`get_db` in FastAPI, `get_session_factory` elsewhere). Domain
  models subclass `app.db.base.Base`. Schema changes go through migrations once P2-T02 provides them; never
  `Base.metadata.create_all` in application code. `get_db` does not commit — the code that changes data commits.

## 3. API conventions

- Business endpoints live under the versioned prefix `/api/v1` (`API_V1_PREFIX`); only the operational probes
  `/health` and `/ready` are unversioned.
- Routers in `app/api/` stay thin: validate with Pydantic schemas from `app/schemas/`, call `services`, return a
  schema. Every error uses the standard envelope (`{"error": {"code", "message", "request_id", "details"?}}`) and
  every response carries `X-Request-ID`.
- Inputs are untrusted: validate type, size and range (SEC-08); request bodies are capped by
  `MAX_REQUEST_BODY_BYTES` (SEC-09).
- Authentication and role checks will be a reusable dependency on every non-probe endpoint (plan.md P2-T04); until
  then no endpoint may expose security data.

## 4. TypeScript coding standards (frontend)

- **Tooling:** `npm run lint` (ESLint, Next.js rules), `npm run typecheck` (`tsc --noEmit`), `npm test` must pass;
  all run in CI. TypeScript `strict` and `noUncheckedIndexedAccess` stay on.
- **Typing:** no `any` (explicit or implied) at any boundary; API responses are typed in `src/lib/api/`.
  Prefer `readonly` properties and `as const`/literal unions for fixed sets.
- **Naming:** React components `PascalCase` in `PascalCase.tsx` files under `src/components/`; other modules
  `kebab-case.ts`; functions and variables `camelCase`; module-level constants `UPPER_SNAKE_CASE`; types
  `PascalCase`.
- **Structure:** keep logic in plain `.ts` modules next to a `*.test.ts` file; `.tsx` files stay thin (the Node test
  runner cannot import `.tsx` — see frontend/README.md "Testing"). All backend calls go through
  `src/lib/api/client.ts`.
- **Errors and data:** show clear unavailable/error states; never fabricate security data, metrics or incidents
  (enforced by `npm run test:render`). `NEXT_PUBLIC_*` variables are public: never put secrets in them.

## 5. Testing conventions

- Tests are written with the feature (plan.md rule 6) and named for the behaviour they prove
  (`test_body_one_byte_over_the_limit_is_rejected`). Reference the plan task and any test.md IDs in the module
  docstring. Modules written before the plan reconciliation cite the retired Phase 1 working-task numbers; the README
  "Development Status" mapping translates them, and they are updated when next edited.
- Unit tests are deterministic and offline: no network, no real credentials, no real LLM. Tests needing real
  services go in `backend/tests/integration/` and skip with an actionable reason when the service is absent.
- Never weaken or delete a test to make a change pass; fix the code or record the gap.
- Commands and the coverage gate (90%, measured at 100%): README "Testing" and "Database".

## 6. Security and secrets

- No secrets in code, tests, images, CI configuration, logs or examples. Example files hold placeholders only
  (`CHANGE_ME`); `.env` files are git-ignored and never committed (checked by `tests/test_project_structure.py`).
- Production configuration refuses a missing or placeholder secret (`Settings` validation; today the database
  password). Every new secret setting gets the same check.
- Test fixtures that need secret-shaped strings use obviously fake values (e.g. `sk-testkey…`, `hunter2-test-value`).
- If a secret is ever committed, treat it as exposed: rotate it first, then remove it from history.

## 7. Branches, commits and change management

These apply from the first commit (the repository is not yet under Git).

- **Default branch:** `main`, always releasable: CI green, documentation matching the code.
- **Branches:** short-lived, one plan task each, named `<type>/<plan-task-id>-<short-description>` in lower case,
  e.g. `feat/p2-t01-domain-model-erd`, `fix/p1-t03-request-size-limit`.
- **Commit messages:** [Conventional Commits](https://www.conventionalcommits.org/) —
  `<type>(<plan-task-id>): <imperative summary>`, subject at most 72 characters, body explaining *why* when it is
  not obvious. Types: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `ci`, `build`.
  Example: `feat(p1-t03): reject oversized request bodies with 413`.
- **Pull requests:** one plan task (or a clearly named part of one) per pull request. The description states the
  plan task ID, the test.md IDs covered, the validation commands run with their actual results, and any known gaps.
  At least one reviewer approves; CI must pass; merge by squash so `main` keeps one commit per change.
- **Task IDs:** only plan.md's IDs (P*n*-T*nn*). Status is tracked in README "Development Status" and
  `frontend/src/config/project-status.ts`; a task is marked complete only when its plan.md acceptance criteria and
  Definition of Done are met, with evidence.

## 8. Documentation conventions

- README sections describe only what exists and has been validated, with commands that work as written.
- Significant or hard-to-reverse decisions (technology choices, module boundaries, security trade-offs) get an ADR
  in `docs/adr/`, copied from `0000-adr-template.md` and numbered sequentially. Accepted ADRs are not rewritten; a
  new ADR supersedes them.
- Changes to understanding.md, plan.md or test.md are deliberate scope changes: make them explicitly, keep the three
  consistent, and say so in the pull request.

# CyberSentinel AI

**Proactive Cybersecurity Threat Detection & Response Platform**

## Purpose

CyberSentinel AI is planned as an enterprise-oriented, agentic AI platform that helps security teams detect, investigate, prioritize and respond to cybersecurity threats. It is designed to be read-only by default, with human approval required for consequential actions.

## Current Implementation Phase

**Phase 2 — Database & Data Models is in progress; Phase 1 — Project Foundation has one task still open (P1-T01:
deliverables done, awaiting peer review and merge).** See Development Status below for the per-task status against plan.md.

Built so far: a FastAPI backend (configuration, logging, error handling, request size limit, health/readiness), a
Next.js frontend shell that calls the backend's health endpoint, automated tests for both, Docker images for local
development, a CI workflow, and database groundwork — PostgreSQL connectivity plus the SQLAlchemy engine, session
factory, declarative Base and request-scoped session dependency. No detection, agents, RAG, threat intelligence,
database schema/migrations, domain models, audit trail or authentication have been implemented.

## Technology Direction

Planned, per the approved project plan (not yet implemented):

- Backend: Python, FastAPI
- Frontend: Next.js, TypeScript
- Agentic AI: LangGraph (LangChain where appropriate)
- Database: PostgreSQL, with pgvector or ChromaDB for vector search
- Deployment: Docker, Docker Compose
- Testing: Pytest, API, integration and end-to-end tests

## Documentation

- [understanding.md](understanding.md) — what and why (requirements)
- [plan.md](plan.md) — how (phased implementation roadmap)
- [test.md](test.md) — how to prove it (testing strategy)
- [docs/conventions.md](docs/conventions.md) — engineering conventions (coding standards, module boundaries, branches and commits)
- [docs/adr/](docs/adr/) — architecture decision records

## Backend Development Environment

Baseline: **Python 3.11.x** (declared in `backend/pyproject.toml`).

```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt   # runtime: requirements.txt
pytest                                 # runs backend/tests and ../tests
ruff check .                           # lint
ruff format --check .                  # formatting
```

Configuration is read from environment variables only (see `.env.example` for names and placeholders; `.env` files are git-ignored and are not loaded automatically). Supported environments: `development` (default), `test`, `production`. Production rejects debug mode, wildcard CORS and a missing or placeholder database password.

Logging uses the standard library. `LOG_LEVEL` sets the level and `LOG_FORMAT` selects `json` (one object per line) or `text` (readable, for local development). Records carry timestamp, level, logger and message plus structured fields, and passwords, tokens, API keys, authorization headers and URL credentials are redacted at output. Request bodies and headers are not logged. This is operational logging, not security audit logging.

Errors use one envelope: `{"error": {"code", "message", "request_id", "details"?}}`. Raise the exception types in `app/core/exceptions.py` (for example `NotFoundError`); their client-facing messages must be safe to show. Every response carries an `X-Request-ID` header (an incoming well-formed value is honored, otherwise one is generated). Unexpected errors return a generic 500 and the diagnostics go to the redacted server log only. Tracebacks are never returned to clients, and `APP_DEBUG` does not change that.

Request bodies larger than `MAX_REQUEST_BODY_BYTES` (default 1 MiB, 1048576; SEC-09) are rejected with 413 and the standard envelope (`"code": "payload_too_large"`) by `app/core/request_size.py`. A declared `Content-Length` over the limit is rejected before the body is read; bodies without one (chunked) or with a wrong one are counted as they stream in and cut off at the limit. The rejection is logged with method, path and sizes only, never body content. No requirement document gives a figure, so 1 MiB is a conservative default for a JSON API; later phases with larger payloads (for example document ingestion) should revisit it.

Probe endpoints (unversioned, unauthenticated): `GET /health` reports that the process is up. `GET /ready` returns 200 only when startup has completed and configuration and logging are in place, otherwise 503. Readiness reports only checks that exist today, including the PostgreSQL connectivity check (see the Database section). Dependency checks are added when the dependency is.

Installed dependencies: FastAPI, Uvicorn, Pydantic, pydantic-settings, psycopg and SQLAlchemy (runtime); pytest, httpx, pytest-cov and ruff (development). Other libraries are added in their planned phases.

## Frontend

Next.js + TypeScript shell in `frontend/`: project name, subtitle, implementation status and placeholder navigation. Its only backend call is the `GET /health` connectivity check, shown as a status on the home page. It displays no security data. See `frontend/README.md`.

Run both locally (the backend must allow the frontend's origin for the browser to read its responses):

```bash
# terminal 1 — backend on :8000
cd backend && source .venv/bin/activate
ALLOWED_ORIGINS=http://localhost:3000 uvicorn app.main:app --port 8000

# terminal 2 — frontend on :3000 (backend URL defaults to http://localhost:8000)
cd frontend && npm install && npm run dev
```

If the backend is stopped, slow, returns an error, or does not list the frontend origin in `ALLOWED_ORIGINS`, the home page shows a clear "unreachable / timed out / error" state instead of connection details.

## Testing

Both apps are tested independently; there is no end-to-end harness yet (that arrives with the E2E tool selected in
plan.md's P15-T01). See `test.md` for the full, eventual testing strategy — this phase only establishes the
foundation it builds on: the pyramid's base, deterministic, offline, no real credentials.

**Backend:**

```bash
cd backend && source .venv/bin/activate
pytest                                            # fast: a few seconds, no PostgreSQL required
pytest --cov=app --cov-report=term-missing        # with coverage; gated at 90% (currently measures 100%)
ruff check . && ruff format --check .             # lint and formatting
```

`backend/tests/conftest.py` provides the suite's shared fixtures — `app` (a freshly built FastAPI app) and
`started_client` (a TestClient with the lifespan run) — plus an autouse fixture that resets configuration and
logging state before and after every test, so tests never see a previous test's environment variables or a
leftover log handler regardless of run order. Coverage is configured in `backend/pyproject.toml`
(`[tool.coverage.*]`) and is opt-in via `--cov` rather than forced into every run, so quick iteration on a single
file isn't slowed down by it. `backend/tests/integration/` holds the one exception to "no PostgreSQL required": see
the Database section below.

**Frontend:** see `frontend/README.md`'s Testing section — in short, `npm test` for unit tests (Node's built-in
runner, no framework), `npm run test:coverage` for the same with a coverage report, and `npm run test:render` as a
build-based substitute for component-rendering tests (explained there, including why true rendering tests aren't
practical with the toolchain chosen so far).

Neither suite calls a real external service, needs internet access, or uses real credentials. Fixtures and the
frontend's injectable `fetchImpl` keep both deterministic.

## Docker (local development)

```bash
docker compose build
docker compose up -d
curl http://localhost:8000/health
curl http://localhost:8000/ready    # "database":"ok" once postgres is healthy too
curl http://localhost:3000/
docker compose down
```

Backend, frontend and PostgreSQL — no other service, since nothing else is used by any approved code yet. All three
are development images/services (hot reload, dev dependencies installed, backend/frontend run as a non-root user)
with container healthchecks; see `backend/Dockerfile`, `frontend/Dockerfile` and `docker-compose.yml` for the
reasoning behind each choice. No `.env` file is required — every variable has a safe, non-sensitive default — and no
secret is baked into any image.

Verified end-to-end on this host (Colima): all three images/services build and start; all three containers report
healthy; `GET /health`, `GET /ready` (`"database":"ok"`) and the frontend's `/` all respond correctly; backend and
frontend run as non-root (`uid=999`/`uid=1000`); hot reload works for both dev servers (confirmed by editing a file
on the host and seeing the running container pick it up); stopping only the `postgres` container while backend keeps
running flips `/ready` to 503 with `"database":"failed"` while `/health` stays 200 — the app-running/database-down
distinction this is meant to prove. One cosmetic, non-blocking issue remains from P1-T11 and is documented in
`frontend/README.md`'s "Docker development notes": the frontend dev server's first `.next/dev` directory creation
intermittently logs one `ENOSPC` error before a mount-attachment race resolves itself within the same boot; it does
not affect health, hot reload, or any request. A hardened, production Docker setup is separate, later work
(plan.md Phase 16).

## Database (PostgreSQL)

```bash
docker compose up -d postgres         # start (or just `docker compose up -d` for everything)
docker compose ps                     # wait for postgres to report "healthy"
curl http://localhost:8000/ready      # "database":"ok" once it is
docker compose down                   # stop; data persists in the postgres_data volume
docker compose down -v                # stop AND wipe the database (full reset)
```

Required environment variables (see `.env.example`; already wired into `docker-compose.yml` with the same safe,
non-sensitive defaults for both the database container and the backend that connects to it):

| Variable | Purpose | Default |
|---|---|---|
| `DB_HOST` | Database host | `localhost` (backend native); `postgres` (backend in Docker, set in `docker-compose.yml`) |
| `DB_PORT` | Database port | `5432` |
| `DB_NAME` | Database name | `cybersentinel` |
| `DB_USER` | Database user | `cybersentinel` |
| `DB_PASSWORD` | Database password | `CHANGE_ME` (rejected outright if `APP_ENV=production` — see `backend/app/core/config.py`) |

`Settings.database_url` (`backend/app/core/config.py`) assembles these into a single SQLAlchemy connection string —
`postgresql+psycopg://...`. The driver is **psycopg** (psycopg3): SQLAlchemy 2.x's recommended choice, ships
prebuilt wheels (`psycopg[binary]`, no C compiler needed in the image), and supports both sync and async use.

SQLAlchemy access layer (P2-T02, SQLAlchemy 2.0.x):

| Component | Where | Notes |
|---|---|---|
| Engine | `app/db/session.py` — `create_db_engine(settings)`, shared cached `get_engine()` | Lazy (never connects on construction); `pool_pre_ping=True`; SQL echo always off; password masked in `str`/`repr` |
| Session factory | `app/db/session.py` — `get_session_factory(engine=None)` | `sessionmaker` bound to the shared engine by default; `autoflush=False` |
| Declarative Base | `app/db/base.py` — `Base` | Empty: no domain models or tables are defined yet |
| FastAPI dependency | `app/db/session.py` — `get_db()` | One session per request; rolled back on an unhandled exception, always closed, never auto-committed |

No ORM models, tables, Alembic configuration or migrations exist yet — nothing calls `Base.metadata.create_all`.

`GET /ready` reports a `"database"` check (`app/db/connection.py`'s `check_database_connection`: a real, short,
bounded connection attempt and a trivial query — no SQLAlchemy involved) alongside the existing `startup`,
`configuration` and `logging` checks, distinguishing "the app is running" (`/health`, unaffected by the database)
from "the app is ready to usefully serve requests" (`/ready`, which now requires the database too). The check never
raises and never logs a password.

Tests: `backend/tests/test_database_config.py`, `test_database_connection.py` and `test_database_session.py` are
unit tests (no PostgreSQL needed — the connection tests point at closed/unroutable addresses to exercise the failure
path deterministically; the session tests rely on SQLAlchemy engines and sessions being lazy).
`backend/tests/integration/` needs a real PostgreSQL — `test_database_connectivity.py` (5 tests, plain psycopg) and
`test_sqlalchemy_connectivity.py` (6 tests, engine/session/`get_db` against the live server) — and skips itself with a
clear, actionable reason when one isn't reachable, so plain `pytest` keeps working with zero setup; run it for real with:

```bash
docker compose up -d postgres
cd backend && DB_PASSWORD=CHANGE_ME pytest tests/integration/ -v
```

`DB_PASSWORD` must be exported for a native (non-Docker) test run: the backend reads settings from the environment only
(no `.env` file is loaded), and without it the connection fails authentication and every integration test skips.
`CHANGE_ME` is the local-only placeholder `docker-compose.yml` gives the database when no `DB_PASSWORD` is set; use
whatever value the container was actually started with. Last verified locally (Colima, `postgres:17-alpine`): 11/11
integration tests pass, and the full backend suite passes 257/257 with 100% coverage against the live database.

## Continuous Integration

GitHub Actions (`.github/workflows/ci.yml`), triggered on push and pull request. Three independent jobs — backend,
frontend, and a Docker build/smoke-test job — so a failure in one doesn't hide results from the others. No job
requires a secret, a production credential, or an external service; everything it runs is also runnable locally
(see the commands documented above and in `frontend/README.md`). This repository has not yet been pushed to a GitHub
remote, so the workflow has not run in GitHub's infrastructure; every check it performs was run and verified locally
for this phase (see Tests, Testing, and Docker sections above).

## Repository Layout

| Path | Purpose |
|---|---|
| `backend/app/` | Backend Python package; one top-level package per module (below) |
| `backend/tests/` | Backend unit tests |
| `backend/tests/integration/` | Tests needing a real PostgreSQL (auto-skip otherwise) |
| `backend/Dockerfile` | Backend local-development container image |
| `frontend/` | Next.js + TypeScript application shell (see `frontend/README.md`) |
| `frontend/Dockerfile` | Frontend local-development container image |
| `docker-compose.yml` | Local development environment (backend + frontend + PostgreSQL) |
| `.github/workflows/` | CI (GitHub Actions) |
| `data/` | Local synthetic data: logs, threat intel, knowledge base |
| `docs/` | Additional documentation, including [docs/conventions.md](docs/conventions.md) (engineering conventions) |
| `docs/adr/` | Architecture decision records; start each one from `0000-adr-template.md` |
| `tests/` | Repository-level tests, including the dependency-direction check |
| `scripts/` | Helper scripts |

Backend modules (`backend/app/`). Each module may import only what [ADR-0001](docs/adr/0001-backend-module-boundaries.md)
allows; `tests/test_dependency_direction.py` enforces it. Detection never imports agent code.

| Module | Layer | Purpose | State |
|---|---|---|---|
| `core/` | Foundation | Configuration, logging, error envelope, request middleware (request ID, size limit), application factory | Implemented |
| `schemas/` | Foundation | Pydantic request/response models for the HTTP API | Implemented (health, error) |
| `db/` | Foundation | PostgreSQL connectivity check, SQLAlchemy engine, sessions, declarative Base | Implemented |
| `models/` | Foundation | ORM domain models | Empty (P2-T02) |
| `detection/` | Domain, deterministic | Event normalization, detection rules, severity policy | Empty (Phases 3–4) |
| `threat_intel/` | Domain, deterministic | Threat-intel provider interface, local feed, indicator enrichment | Empty (Phase 8) |
| `rag/` | Domain, AI | Knowledge corpus, retrieval, MITRE ATT&CK knowledge | Empty (Phase 9) |
| `approvals/` | Domain, governance | Human approval workflow, simulated execution records | Empty (Phase 11) |
| `agents/` | Domain, AI | LangGraph workflow, agents, LLM abstraction, tool registry | Empty (Phases 6–11) |
| `services/` | Application | Use cases coordinating the modules | Implemented (readiness) |
| `api/` | Application | HTTP routers; thin, delegate to `services` | Implemented (probes, v1 router) |

The UI is the separate `frontend/` application, which calls the backend only through `frontend/src/lib/api/client.ts`.

## Development Status

Task IDs and titles are plan.md's, which is the approved plan. **Phase 1 — Project Foundation: three of four tasks
complete; P1-T01's deliverables are done and await the peer review and merge its Definition of Done requires.** **Phase 2 — Database & Data Models: in progress (P2-T02
groundwork only).** Phases 3–16: not started.

| Plan task | Status |
|---|---|
| P1-T01 — Repository structure and conventions | **In progress — deliverables done, review pending.** Done: module layout with a package per planned module including `threat_intel/` and `approvals/`, per-module purpose statements (Repository Layout above), dependency-direction rules ([ADR-0001](docs/adr/0001-backend-module-boundaries.md), status Proposed) enforced by `tests/test_dependency_direction.py`, coding standards and branch/commit conventions ([docs/conventions.md](docs/conventions.md)), ADR folder and template, `.gitignore` covering secrets and local data. Outstanding: peer review against NFR-01 and merge (Definition of Done) — needs a reviewer and a Git repository; on approval, set ADR-0001 to Accepted |
| P1-T02 — Configuration and secrets management approach | Done |
| P1-T03 — Backend skeleton and observability baseline | Done — the request size limit (413) completes it |
| P1-T04 — Frontend skeleton and quality gates | Done |
| P2-T01 — Domain model and ERD | Not started |
| P2-T02 — Schema and migrations | **In progress — groundwork completed.** Done and validated against a live PostgreSQL: psycopg connectivity and `/ready` check, database configuration, SQLAlchemy engine, session factory, declarative Base and the FastAPI `get_db` session dependency (11 integration tests). Outstanding: migration tooling and the versioned, reversible migration set; constraints (foreign keys, NOT NULL, enums, unique keys); indexes on query paths; least-privilege database roles (app role without DDL rights or audit-row delete); tests T-DB-01..T-DB-05 |
| P2-T03 — Audit log design and append-only enforcement | Not started |
| P2-T04 — Authentication and RBAC | Not started |

Phase 1 was delivered as twelve smaller working tasks, numbered P1-T01..P1-T12 in earlier prompts and the
previous version of this table. Those numbers are retired. Each one maps onto plan.md by matching its content to the
plan tasks' implementation requirements, because plan.md itself does not list the working tasks:

| Working task (retired numbering) | Plan task |
|---|---|
| Repository & project structure | P1-T01 |
| Backend Python environment; Configuration & environment management | P1-T02 |
| FastAPI application foundation; Logging foundation; Error handling foundation; Health & readiness endpoints | P1-T03 |
| Next.js frontend foundation; Backend–frontend integration | P1-T04 |
| Testing foundation; CI validation | Quality gates across P1-T03/P1-T04 (the CI workflow also anticipates P15-T01) |
| Docker development foundation | Ahead of plan: an early, development-only part of P16-T01 |
| "P2-T01 PostgreSQL database foundation", "P2-T02 SQLAlchemy configuration & session" | Groundwork for plan P2-T02 (above) |

### Phase 1 acceptance summary

Snapshot recorded when the twelve working tasks finished, before the database work and before reconciliation with
plan.md; figures are as of then. The table above is the current status.

- **Backend:** 193 automated unit tests pass with no PostgreSQL running (plus 5 integration tests that skip without
  one and pass against a real one — see Database section above); 100% line and branch coverage with a live database,
  99%+ without (gate: 90%); `ruff check`/`ruff format --check` clean; FastAPI app with configuration, logging, error
  handling, health/readiness and now database connectivity, all backed by tests.
- **Frontend:** 44 automated tests pass; 100% line / 96.55% branch coverage; `tsc --noEmit` and `eslint` clean;
  `next build` succeeds; a build-based rendered-output check confirms no fabricated security data is shown anywhere.
- **Integration:** the frontend calls the backend's `/health` endpoint from the browser and shows a real connectivity
  state (connected/unavailable/timeout/error), verified against a live backend and against simulated failures.
- **Docker:** both images build; both containers pass their healthchecks; both run as non-root; hot reload verified
  working for both services; one cosmetic, non-functional logging quirk documented (see Docker section above).
- **CI:** a three-job GitHub Actions workflow mirrors all of the above; every check in it was run and passed locally
  (the workflow itself has not executed on GitHub's infrastructure yet, since this repository has no remote).
- **Security baseline carried through every task:** no secrets in source, example env files, or CI config; least
  privilege in both containers; a generic, non-leaking error envelope; redacted logs; CORS closed by default.
- **Known limitations**, none blocking: backend has no configured type checker (mypy/pyright) yet; frontend's
  `eslint-config-next` dependency chain has a documented, unpatched, dev-tooling-only advisory; the CI workflow is
  unverified on GitHub's actual infrastructure pending a remote.

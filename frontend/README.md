# CyberSentinel AI — Frontend

Next.js (App Router) + TypeScript application shell. **Foundation only:** it shows the project name, subtitle,
implementation status, a placeholder navigation for future sections and the backend connectivity status. Its only
backend call is `GET /health`. It shows no security data.

## Requirements

- Node.js >= 22.18 (the unit tests run `.ts` files with Node's built-in type stripping; no test framework needed)

## Commands

```bash
npm install
npm run dev           # http://localhost:3000
npm run build
npm run lint          # ESLint (eslint-config-next)
npm run typecheck     # tsc --noEmit, strict mode
npm test              # node --test for src/**/*.test.ts
npm run test:coverage # same tests, with Node's built-in coverage report
npm run test:render   # build, then check the actual rendered HTML (see "Testing" below)
```

## Configuration

Copy `.env.example` to `.env.local`.

| Variable | Purpose |
|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | Backend base URL (default `http://localhost:8000`). |

`NEXT_PUBLIC_*` variables are embedded in the browser bundle **at build time** (changing it needs a rebuild/restart).
Never put secrets in them, and do not hard-code environment-specific URLs in source.

The browser calls the backend directly, so the backend must list this app's origin in its `ALLOWED_ORIGINS`
(for example `ALLOWED_ORIGINS=http://localhost:3000`). Without it the browser blocks the response and the page shows
"Backend unreachable".

## Backend connectivity

```
BackendStatus (client component)
   -> checkBackendConnection()   maps every outcome to a state
   -> fetchHealth() / API client   GET {NEXT_PUBLIC_API_BASE_URL}/health
   -> backend
```

`src/lib/api/client.ts` is a small reusable client: JSON GET only, 5 s timeout (also enforced if `fetch` ignores its
abort signal), caller cancellation, credential-free requests, path validation, and validation of every response body
through a `parse` function. Failures are `ApiError`s with a `kind`: `unavailable`, `timeout`, `http_error`,
`invalid_response` or `aborted`. Backend response bodies and network error text are never surfaced; the UI shows fixed
messages per kind.

## Testing

**Unit tests** (`npm test`, `src/**/*.test.ts`) run with Node's built-in test runner against plain `.ts` modules
only — no test framework, no jsdom. This is a real constraint, not a choice made per file: Node's native TypeScript
support strips type annotations but does **not** transform JSX, so it cannot import a `.tsx` file at all (confirmed:
importing one throws `ERR_UNKNOWN_FILE_EXTENSION`). Consequently:

- All business logic that needs testing lives in plain `.ts` modules (`src/lib/`, `src/config/`) — components
  (`.tsx`) stay thin and import that logic rather than holding it. `isActiveNavItem` (navigation shell),
  `classifyRequestFailure` and `TONE_TO_BADGE` (connection view) were pulled out of components for exactly this
  reason, as was `connection-view.ts` (a `BadgeTone` import from a `.tsx` file is fine *as a type-only import* —
  Node erases `import type` before resolving it — but a value import is not).
- Genuine component-level rendering tests (e.g. "does `<Sidebar>` render this link") are **not practical** with this
  toolchain and are not attempted here. That needs a browser or a JSX-capable test runner (Vitest/RTL, or the
  Playwright-based E2E tool plan.md schedules at P15-T01) — deliberately not added in this phase to avoid
  introducing a frontend test framework ahead of when the project actually needs one.
- As a practical, honest substitute for "does the app render correctly", `npm run test:render` builds the app and
  runs `scripts/check-rendered-output.mjs` against Next's real prerendered HTML output (`.next/server/app/*.html`):
  it checks the home page content, that every nav link exists, that every placeholder page is labelled
  "not implemented", that the 404 page works, and that no page contains fabricated-looking security data (counts of
  "incidents"/"alerts", "MTTR", "risk score", etc.). This exercises the actual Next.js renderer, not a mock of it.
  It's slower than the unit suite (a full build) and writes to `.next/`, so it's a separate script rather than part
  of `npm test`.

All of the above are deterministic and offline: `npm test`/`test:coverage` touch no filesystem or network, and
`npm run build` / `test:render` have `NEXT_TELEMETRY_DISABLED=1` set in their scripts so Next's build telemetry
(enabled by default) never makes an outbound request.

## Structure

```
src/app/          routes and layout (/, /[section] placeholders, not-found)
src/components/   AppShell, Sidebar, PageHeader, StatusBadge, PlaceholderPage
src/config/       navigation and static project-status data (plan.md task IDs; maintained by hand)
src/lib/          environment parsing
src/lib/api/      API client, error type, health call, connection-status/view mapping
scripts/          check-rendered-output.mjs (used by npm run test:render)
```

Every `.ts` file next to a same-named `*.test.ts` is covered by the unit suite.

Navigation entries (Dashboard, Incidents, Alerts, Investigations, Threat Intelligence, Analytics, AI SOC Analyst) are
defined once in `src/config/navigation.ts`; each opens a page labelled as a not-implemented placeholder.

## Docker development notes

The Docker dev image (`Dockerfile`, run via the repo root's `docker-compose.yml`) runs `next dev --webpack`,
not the default Turbopack. This was forced by two issues found while validating P1-T11 against a real bind mount
on Colima/VirtioFS (macOS):

- **Turbopack's dev filesystem cache** failed to fsync onto the anonymous volume used for `.next`
  (`I/O error (os error 5)`). It self-disables and keeps working from memory, but logs the error first.
- **Turbopack's dev server never detected host file edits at all** made through the bind mount (confirmed: the edited
  file was correctly visible inside the container immediately; Turbopack just never recompiled). There is no known
  working polling option for Turbopack's watcher yet.

Webpack's older watcher does support polling (`WATCHPACK_POLLING=true`, set in the Dockerfile, plus
`watchOptions.pollIntervalMs` in `next.config.ts`), which sidesteps both problems at once, and hot reload was
confirmed working end-to-end with it (edit on host → container serves the change within ~1-2s). Given both issues are
specific to Turbopack, the Docker image uses `--webpack` instead. `watchOptions.pollIntervalMs` in `next.config.ts`
is simply ignored (not harmful) by native `npm run dev`, which keeps using Turbopack and is unaffected by any of
this.

**Known, accepted limitation:** the container's first `mkdir .next/dev` intermittently fails once with `ENOSPC`
before the anonymous volume mount is fully attached (observed consistently across restarts in this environment),
then succeeds on an internal retry within the same boot. It is cosmetic: disk/inode space were confirmed healthy
every time this was checked, the server always reaches "Ready" immediately after, and every health check, hot-reload
test, and HTTP request succeeded regardless. Not resolved further — it appears to be a VirtioFS mount-timing
characteristic of this host, not something fixable from application config.

## Notes

- ESLint is pinned to 9.x: `eslint-config-next` 16 does not yet run on ESLint 10 (its `eslint-plugin-react` fails
  with `getFilename is not a function`). Revisit when Next updates its lint config.
- `npm audit` reports 5 high-severity findings, all from one unpatched transitive chain
  (`braces` ≤3.0.3 → `micromatch` → `fast-glob` → `@next/eslint-plugin-next` → `eslint-config-next`), a DoS via deeply
  nested glob patterns in lint tooling only. No fix exists upstream for any released `braces` version; the only path
  `npm audit fix --force` offers is downgrading `eslint-config-next` two major versions to 14.2.35, mismatched with
  this project's Next 16 and a worse trade-off than the (non-network-reachable, dev-tooling-only) advisory. Revisit
  when a patched `braces` ships.
- Basic security headers are set in `next.config.ts`. A Content-Security-Policy is planned for a later hardening task.
- `next dev` may generate `AGENTS.md` / `CLAUDE.md` when it detects an AI coding agent. They are not part of this
  project and were removed.

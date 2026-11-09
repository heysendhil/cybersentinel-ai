# CyberSentinel AI frontend — LOCAL DEVELOPMENT image (P1-T11, Docker Development Foundation).
#
# This is not a production image: it runs `next dev` and is built to be used with a source bind mount
# (see docker-compose.yml). A production image (next build + next start, or a static export) is
# separate, later work (plan.md Phase 16, P16-T01) and should not reuse this file as-is.

FROM node:22-alpine

# Disabled at the image level (belt-and-suspenders with the same setting in package.json's npm
# scripts and in docker-compose.yml): Next's build/dev telemetry must never phone home from here.
ENV NEXT_TELEMETRY_DISABLED=1

# Recognized directly by webpack/watchpack: polls for file changes instead of relying on native
# filesystem events, which don't reach the dev server from host edits made through the bind mount in
# docker-compose.yml (confirmed by testing). Paired with watchOptions.pollIntervalMs in next.config.ts.
ENV WATCHPACK_POLLING=true

WORKDIR /app

# package.json/package-lock.json first (own layer) so editing source doesn't invalidate `npm ci`.
COPY package.json package-lock.json ./
RUN npm ci

# Baseline copy of the source (so the image is runnable standalone, e.g. in CI, without a bind mount).
# docker-compose.yml bind-mounts the project directory on top of this for live editing; node_modules
# and .next are excluded from that mount (see docker-compose.yml) so this image's own copies are used.
COPY . .

# node_modules and .next are what docker-compose.yml mounts as anonymous volumes (see its comments).
# An anonymous volume's initial content and ownership are copied from whatever already exists at that
# path in the image; node_modules already exists (from npm ci above), but .next does not (nothing
# creates it until `next dev` runs), so it must be created here explicitly — otherwise Docker seeds
# that volume as root-owned and the "node" user below cannot write to it (EACCES on first page load).
RUN mkdir -p .next && chown -R node:node /app

# The official image already ships an unprivileged "node" user (uid 1000); least privilege, no need
# to create another one.
USER node

EXPOSE 3000

# No curl/wget added just for this: Node's own http client can make the request, keeping the image minimal.
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
    CMD node -e "require('http').get('http://127.0.0.1:3000/', r => process.exit(r.statusCode === 200 ? 0 : 1)).on('error', () => process.exit(1))"

# --webpack (not the default Turbopack): Turbopack's dev server does not reach a working file-watch
# setup over this bind mount (see the WATCHPACK_POLLING comment above and next.config.ts); webpack's
# older, more configurable watcher with polling enabled does. Native (non-Docker) dev keeps the faster
# Turbopack default via `npm run dev` (package.json), unaffected by any of this.
#
# Known, benign, harmless startup race (documented, not fixed — see frontend/README.md "Docker
# development notes"): the first `mkdir '.next/dev'` sometimes fails with ENOSPC before the anonymous
# volume mount is fully attached, then succeeds on an internal retry within the same boot. The server
# starts and serves correctly afterward every time this was observed; health checks and all requests
# pass regardless.
CMD ["npx", "next", "dev", "--webpack", "--hostname", "0.0.0.0", "--port", "3000"]

import type { NextConfig } from "next";

const securityHeaders = [
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
];

const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  async headers() {
    return [{ source: "/:path*", headers: securityHeaders }];
  },
  // Only applies in the Docker dev image, which runs `next dev --webpack` (see frontend/Dockerfile):
  // native filesystem change events from host edits (via the bind mount in docker-compose.yml) do not
  // reach the dev server in that setup — confirmed by testing: editing a file on the host was visible
  // inside the container immediately (the bind mount itself works), but the dev server never
  // recompiled. Polling works reliably across that boundary. This has no effect under Turbopack
  // (used by native, non-Docker `npm run dev`), which does not read this option — that's the reason
  // the Docker image uses webpack instead: Turbopack's dev server has no working equivalent yet.
  watchOptions: { pollIntervalMs: 500 },
};

export default nextConfig;

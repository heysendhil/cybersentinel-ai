"use client";

import { useEffect, useState } from "react";

import { StatusBadge } from "@/components/StatusBadge";
import { createApiClient } from "@/lib/api/client";
import { TONE_TO_BADGE } from "@/lib/api/connection-view";
import { checkBackendConnection, describeConnection, type BackendConnection } from "@/lib/api/connection-status";

type FinishedConnection = Exclude<BackendConnection, { state: "aborted" }>;
type ViewState = { readonly phase: "checking" } | { readonly phase: "done"; readonly result: FinishedConnection };

/** Calls the backend health endpoint from the browser and shows whether the backend is reachable. */
export function BackendStatus({ apiBaseUrl }: { readonly apiBaseUrl: string }) {
  const [view, setView] = useState<ViewState>({ phase: "checking" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const client = createApiClient({ baseUrl: apiBaseUrl });
    void checkBackendConnection(client, controller.signal).then((result) => {
      if (result.state !== "aborted") {
        setView({ phase: "done", result });
      }
    });
    return () => controller.abort();
  }, [apiBaseUrl, attempt]);

  const recheck = () => {
    setView({ phase: "checking" });
    setAttempt((count) => count + 1);
  };

  const checking = view.phase === "checking";
  const description = view.phase === "done" ? describeConnection(view.result) : undefined;

  return (
    <div className="connection">
      <div role="status" aria-live="polite">
        {description ? (
          <>
            <StatusBadge tone={TONE_TO_BADGE[description.tone]}>{description.title}</StatusBadge>
            <p>{description.detail}</p>
          </>
        ) : (
          <>
            <StatusBadge tone="neutral">Checking…</StatusBadge>
            <p>Checking the backend connection.</p>
          </>
        )}
      </div>
      <button type="button" className="button" onClick={recheck} disabled={checking}>
        Check again
      </button>
    </div>
  );
}

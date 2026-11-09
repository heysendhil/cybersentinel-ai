import type { ApiClient } from "./client.ts";
import { ApiError } from "./errors.ts";
import { fetchHealth } from "./health.ts";

export type BackendConnection =
  | { readonly state: "connected"; readonly service: string }
  | { readonly state: "unavailable" }
  | { readonly state: "timeout" }
  | { readonly state: "http_error" }
  | { readonly state: "invalid_response" }
  | { readonly state: "aborted" };

/** Checks the backend health endpoint and maps every outcome to a simple state. Never throws. */
export async function checkBackendConnection(client: ApiClient, signal?: AbortSignal): Promise<BackendConnection> {
  try {
    const health = await fetchHealth(client, signal ? { signal } : undefined);
    return { state: "connected", service: health.service };
  } catch (error) {
    if (error instanceof ApiError) {
      return { state: error.kind };
    }
    return { state: "unavailable" };
  }
}

export type ConnectionDescription = {
  readonly tone: "ok" | "error";
  readonly title: string;
  readonly detail: string;
};

/** User-facing text for a finished check. Never includes backend or network error details. */
export function describeConnection(connection: Exclude<BackendConnection, { state: "aborted" }>): ConnectionDescription {
  switch (connection.state) {
    case "connected":
      return {
        tone: "ok",
        title: "Connected",
        detail: `The backend reported that it is healthy (service: ${connection.service}).`,
      };
    case "timeout":
      return {
        tone: "error",
        title: "Backend did not respond in time",
        detail: "The backend took too long to answer. It may be starting up or overloaded. Try again shortly.",
      };
    case "http_error":
      return {
        tone: "error",
        title: "Backend returned an error",
        detail: "The backend responded, but not with a healthy status.",
      };
    case "invalid_response":
      return {
        tone: "error",
        title: "Unexpected response from backend",
        detail: "The backend answered, but the response was not in the expected format.",
      };
    case "unavailable":
      return {
        tone: "error",
        title: "Backend unreachable",
        detail:
          "The application could not reach the backend. Check that it is running and that the API URL is configured correctly.",
      };
  }
}

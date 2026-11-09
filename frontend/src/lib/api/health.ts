import type { ApiClient, RequestOptions } from "./client.ts";
import { ApiError } from "./errors.ts";

/** Response of the backend `GET /health` endpoint. */
export type HealthResponse = {
  readonly status: "ok";
  readonly service: string;
};

const MAX_SERVICE_NAME_LENGTH = 100;

/** Validates an untrusted health response body. */
export function parseHealthResponse(data: unknown): HealthResponse {
  if (
    typeof data === "object" &&
    data !== null &&
    "status" in data &&
    "service" in data &&
    data.status === "ok" &&
    typeof data.service === "string" &&
    data.service.length > 0 &&
    data.service.length <= MAX_SERVICE_NAME_LENGTH
  ) {
    return { status: "ok", service: data.service };
  }
  throw new ApiError("invalid_response", "Unexpected health response");
}

export function fetchHealth(client: ApiClient, options?: RequestOptions): Promise<HealthResponse> {
  return client.get("/health", parseHealthResponse, options);
}

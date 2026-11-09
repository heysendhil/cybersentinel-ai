export type ApiErrorKind =
  /** Network failure: backend down, DNS failure, connection refused, blocked by CORS. */
  | "unavailable"
  /** No complete response within the time limit. */
  | "timeout"
  /** The backend answered with a non-2xx status. */
  | "http_error"
  /** The backend answered 2xx but the body was not valid JSON or not the expected shape. */
  | "invalid_response"
  /** The caller cancelled the request. */
  | "aborted";

/**
 * Error thrown by the API client. `message` is a fixed, generic description for developers and never
 * contains response bodies or underlying network error text. Do not render it to users; map `kind`
 * to user-facing text instead (see connection-status.ts).
 */
export class ApiError extends Error {
  readonly kind: ApiErrorKind;
  readonly status: number | undefined;

  constructor(kind: ApiErrorKind, message: string, status?: number) {
    super(message);
    this.name = "ApiError";
    this.kind = kind;
    this.status = status;
  }
}

import { ApiError } from "./errors.ts";

export const DEFAULT_TIMEOUT_MS = 5000;

export type FetchLike = (input: string, init?: RequestInit) => Promise<Response>;

export type ApiClientOptions = {
  /** Backend base URL, e.g. from NEXT_PUBLIC_API_BASE_URL. Trailing slashes are ignored. */
  readonly baseUrl: string;
  readonly timeoutMs?: number;
  /** Injectable for tests. Defaults to the global fetch. */
  readonly fetchImpl?: FetchLike;
};

export type RequestOptions = {
  /** Lets the caller cancel the request (for example when a component unmounts). */
  readonly signal?: AbortSignal;
};

export type ApiClient = {
  /**
   * GET a JSON resource. `parse` validates the untrusted response body and must throw if it is not
   * the expected shape. Failures are always reported as ApiError with a stable `kind`.
   */
  get<T>(path: string, parse: (data: unknown) => T, options?: RequestOptions): Promise<T>;
};

function assertValidPath(path: string): void {
  // Must be a same-host absolute path: rejects "health", "//other-host/x" and "https://other-host/x".
  if (!path.startsWith("/") || path.startsWith("//")) {
    throw new Error("API path must start with a single '/'");
  }
}

/**
 * Turns whatever `Promise.race([request, timeout])` rejected with into a stable ApiError, given the
 * timing flags observed at that point. A pure function, deliberately separated from the timers and
 * AbortControllers around it, so this policy (what counts as a timeout vs. an outage vs. a
 * cancellation) is directly unit-testable without racing real clocks or microtasks.
 */
export function classifyRequestFailure(error: unknown, flags: { timedOut: boolean; callerAborted: boolean }): ApiError {
  if (error instanceof ApiError) {
    return error;
  }
  if (flags.timedOut) {
    return new ApiError("timeout", "Request timed out");
  }
  if (flags.callerAborted) {
    return new ApiError("aborted", "Request was cancelled");
  }
  // Underlying network error text is intentionally discarded (it can contain hosts and internals).
  return new ApiError("unavailable", "Backend could not be reached");
}

export function createApiClient(options: ApiClientOptions): ApiClient {
  const baseUrl = options.baseUrl.replace(/\/+$/, "");
  const timeoutMs = options.timeoutMs ?? DEFAULT_TIMEOUT_MS;
  const doFetch: FetchLike = options.fetchImpl ?? ((input, init) => fetch(input, init));

  async function get<T>(path: string, parse: (data: unknown) => T, requestOptions?: RequestOptions): Promise<T> {
    assertValidPath(path);
    const callerSignal = requestOptions?.signal;
    if (callerSignal?.aborted) {
      throw new ApiError("aborted", "Request was cancelled");
    }

    const controller = new AbortController();
    const abortFromCaller = () => controller.abort();
    callerSignal?.addEventListener("abort", abortFromCaller, { once: true });

    let timedOut = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    // Raced against the request so a fetch implementation that ignores `signal` still times out.
    const timeout = new Promise<never>((_, reject) => {
      timer = setTimeout(() => {
        timedOut = true;
        controller.abort();
        reject(new ApiError("timeout", "Request timed out"));
      }, timeoutMs);
    });

    const request = (async (): Promise<T> => {
      const response = await doFetch(`${baseUrl}${path}`, {
        method: "GET",
        headers: { Accept: "application/json" },
        credentials: "omit",
        cache: "no-store",
        signal: controller.signal,
      });
      if (!response.ok) {
        // The body is deliberately not read: backend error details are never surfaced to users.
        throw new ApiError("http_error", "Backend returned an error status", response.status);
      }
      let data: unknown;
      try {
        data = await response.json();
      } catch {
        throw new ApiError("invalid_response", "Response body was not valid JSON");
      }
      try {
        return parse(data);
      } catch {
        throw new ApiError("invalid_response", "Response did not have the expected shape");
      }
    })();

    try {
      return await Promise.race([request, timeout]);
    } catch (error) {
      throw classifyRequestFailure(error, { timedOut, callerAborted: callerSignal?.aborted ?? false });
    } finally {
      clearTimeout(timer);
      callerSignal?.removeEventListener("abort", abortFromCaller);
    }
  }

  return { get };
}

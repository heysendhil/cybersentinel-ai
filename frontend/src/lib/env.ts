export const DEFAULT_API_BASE_URL = "http://localhost:8000";

/**
 * Validate and normalise the backend base URL (http/https only, no trailing slash).
 * Throws on invalid input so a misconfiguration fails fast instead of producing broken requests later.
 */
export function parseApiBaseUrl(raw: string | undefined): string {
  const value = raw?.trim() || DEFAULT_API_BASE_URL;
  let url: URL;
  try {
    url = new URL(value);
  } catch {
    throw new Error("NEXT_PUBLIC_API_BASE_URL must be a valid absolute URL");
  }
  if (url.protocol !== "http:" && url.protocol !== "https:") {
    throw new Error("NEXT_PUBLIC_API_BASE_URL must use http or https");
  }
  if (url.username || url.password) {
    throw new Error("NEXT_PUBLIC_API_BASE_URL must not contain credentials");
  }
  return value.replace(/\/+$/, "");
}

/** Backend base URL for future API calls. Public by design: never put secrets in NEXT_PUBLIC_* variables. */
export function getApiBaseUrl(): string {
  // Next.js inlines NEXT_PUBLIC_* variables only for this exact static access form.
  return parseApiBaseUrl(process.env.NEXT_PUBLIC_API_BASE_URL);
}

import type { Session } from "@/types/api";

const BASE = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "");
const SIGNED_IN_HINT = "stylefit.signedIn";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code: string,
    readonly fields: Record<string, string> = {},
  ) {
    super(message);
    this.name = "ApiError";
  }
}

// The access token lives only in memory. The refresh token is an HttpOnly cookie that scripts cannot read.
let accessToken: string | null = null;
let refreshing: Promise<Session | null> | null = null;
let onSessionLost: () => void = () => {};

export function setAccessToken(token: string | null): void {
  accessToken = token;
  try {
    if (token) localStorage.setItem(SIGNED_IN_HINT, "1");
    else localStorage.removeItem(SIGNED_IN_HINT);
  } catch {
    // Storage is blocked. The hint only avoids one unnecessary request, so carry on.
  }
}

/** True when an earlier visit signed in, so restoring the session is worth a request. */
export function mayHaveSession(): boolean {
  try {
    return localStorage.getItem(SIGNED_IN_HINT) === "1";
  } catch {
    return true;
  }
}

export function setSessionLostHandler(handler: () => void): void {
  onSessionLost = handler;
}

export function assetUrl(path: string): string {
  return path.startsWith("/api") ? BASE + path : path;
}

/** Exchange the refresh cookie for a new access token. Simultaneous callers share one request. */
export function refreshSession(): Promise<Session | null> {
  refreshing ??= fetch(`${BASE}/api/auth/refresh`, { method: "POST", credentials: "include" })
    .then(async (response) => {
      if (!response.ok) {
        // Only a definite "no" ends the session. A server hiccup must not sign people out.
        if (response.status === 401) setAccessToken(null);
        return null;
      }
      const session = (await response.json()) as Session;
      setAccessToken(session.access_token);
      return session;
    })
    .catch(() => null)
    .finally(() => {
      refreshing = null;
    });
  return refreshing;
}

type Query = Record<string, string | number | boolean | string[] | undefined | null>;

export function queryString(query: Query = {}): string {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (Array.isArray(value)) value.forEach((entry) => params.append(key, entry));
    else if (value !== undefined && value !== null && value !== "" && value !== false) params.set(key, String(value));
  }
  const text = params.toString();
  return text ? `?${text}` : "";
}

interface Options {
  method?: string;
  body?: unknown;
  query?: Query;
  signal?: AbortSignal;
}

async function send(path: string, { method = "GET", body, query, signal }: Options, retry = true): Promise<Response> {
  const isForm = body instanceof FormData;
  const headers = new Headers();
  if (body !== undefined && !isForm) headers.set("Content-Type", "application/json");
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
  let response: Response;
  try {
    response = await fetch(`${BASE}/api${path}${queryString(query)}`, {
      method,
      headers,
      signal,
      credentials: "include",
      body: isForm ? body : body === undefined ? undefined : JSON.stringify(body),
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError("We could not reach the server. Check your connection and try again.", 0, "network_error");
  }
  if (response.status === 401 && retry && accessToken) {
    if (await refreshSession()) return send(path, { method, body, query, signal }, false);
    if (!accessToken) onSessionLost();
  }
  if (!response.ok) throw await toError(response);
  return response;
}

async function toError(response: Response): Promise<ApiError> {
  try {
    const { error } = (await response.json()) as { error: { code: string; message: string; fields?: Record<string, string> } };
    return new ApiError(error.message, response.status, error.code, error.fields);
  } catch {
    return new ApiError("The server is not responding properly. Try again in a moment.", response.status, "unexpected_response");
  }
}

export async function request<T>(path: string, options: Options = {}): Promise<T> {
  const response = await send(path, options);
  return (response.status === 204 ? undefined : await response.json()) as T;
}

export async function requestBlob(path: string, signal?: AbortSignal): Promise<Blob> {
  return (await send(path, { signal })).blob();
}

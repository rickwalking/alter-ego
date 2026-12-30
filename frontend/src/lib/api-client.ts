import { z } from "zod";

import { HTTP_STATUS } from "@/constants/api";
import {
  AUTH_LOGIN_REDIRECT_PARAM,
  ACCOUNT_ERROR_CODES,
} from "@/constants/auth";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import {
  FORBIDDEN_PATH,
  PAUSED_PATH,
  PUBLIC_ROUTE_PATHS,
} from "@/constants/public-routes";

export const apiResponseSchema = z.object({
  success: z.boolean(),
  data: z.unknown().optional(),
  message: z.string().optional(),
});

export const errorResponseSchema = z.object({
  success: z.literal(false),
  error: z.object({
    code: z.string(),
    message: z.string(),
    details: z.unknown().optional(),
  }),
});

function redirectToLoginAfterUnauthorized(): void {
  if (typeof window === "undefined") {
    return;
  }
  const redirect = `${window.location.pathname}${window.location.search}`;
  const params = new URLSearchParams();
  params.set(AUTH_LOGIN_REDIRECT_PARAM, redirect);
  window.location.href = `${PUBLIC_ROUTE_PATHS.LOGOUT}?${params.toString()}`;
}

export class ApiError extends Error {
  /** The raw FastAPI `detail` (e.g. the 422 validation list). */
  public detail?: unknown;
  /** How much there was of what is used up, when the API says so. */
  public limit?: number;

  constructor(
    public status: number,
    message: string,
    public code?: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

interface ApiErrorBody {
  message?: string;
  code?: string;
  detail?: unknown;
  limit?: number;
}

/** The owner paused the company: its people are told so wherever they are. */
const COMPANY_PAUSED = "company_paused";
const JSON_CONTENT_TYPE = "application/json";

async function parseErrorBody(
  response: Response,
): Promise<ApiErrorBody | null> {
  return (await response.json().catch(() => null)) as ApiErrorBody | null;
}

/**
 * Issue a JSON fetch (shared by apiCall + apiCallNoContent), with the session unless
 * the caller leaves it out.
 */
function fetchWithCredentials(
  url: string,
  options?: RequestInit,
): Promise<Response> {
  return fetch(url, {
    credentials: "include",
    ...options,
    headers: {
      "Content-Type": JSON_CONTENT_TYPE,
      ...(options?.headers as Record<string, string> | undefined),
    },
  });
}

const ERR_INVALID_API_DATA = "Invalid data from API";

/** Message used when an auth error body carries none. */
const AUTH_FALLBACK_MESSAGES: Readonly<Partial<Record<number, string>>> = {
  [HTTP_STATUS.UNAUTHORIZED]: "Unauthorized",
  [HTTP_STATUS.FORBIDDEN]: "Forbidden",
};

/** Send the browser to ``path`` (a no-op outside the browser). */
function navigateInBrowser(path: string): void {
  if (typeof window === "undefined") {
    return;
  }
  window.location.href = path;
}

/**
 * Open the change-password page, unless it is the page already open: loading it
 * again would repeat the refused request, and the user could never type.
 */
function openPasswordChange(): void {
  if (
    typeof window !== "undefined" &&
    window.location.pathname !== DASHBOARD_ROUTES.ACCOUNT_PASSWORD
  ) {
    navigateInBrowser(DASHBOARD_ROUTES.ACCOUNT_PASSWORD);
  }
}

/** A 403 telling the user to change an admin-issued password first. */
function isPasswordChangeRequired(
  status: number,
  code: string | undefined,
): boolean {
  return (
    status === HTTP_STATUS.FORBIDDEN &&
    code === ACCOUNT_ERROR_CODES.CHANGE_REQUIRED
  );
}

/**
 * The 401 login redirect, the change-password redirect of a 403
 * `password_change_required` (always: the user cannot use the app until the
 * password is changed), and (when ``forbiddenRedirect``) the 403 page redirect.
 */
function redirectForAuthStatus(
  status: number,
  forbiddenRedirect: boolean,
  code?: string,
): void {
  if (status === HTTP_STATUS.UNAUTHORIZED) {
    redirectToLoginAfterUnauthorized();
    return;
  }
  if (isPasswordChangeRequired(status, code)) {
    openPasswordChange();
    return;
  }
  if (status !== HTTP_STATUS.FORBIDDEN) {
    return;
  }
  if (code === COMPANY_PAUSED) {
    navigateInBrowser(PAUSED_PATH);
  } else if (forbiddenRedirect) {
    navigateInBrowser(FORBIDDEN_PATH);
  }
}

/**
 * Map non-OK HTTP statuses to `ApiError`, threading the 401 login redirect and
 * (unless ``forbiddenRedirect`` is false) the 403 page redirect. Returns
 * normally when the response is OK; the caller then parses the body (or skips
 * it, for No Content responses).
 */
async function throwIfErrorResponse(
  response: Response,
  forbiddenRedirect = true,
): Promise<void> {
  if (response.ok) {
    return;
  }
  const { status } = response;
  const errorData = await parseErrorBody(response);
  redirectForAuthStatus(status, forbiddenRedirect, errorData?.code);
  throw toApiError(status, errorData);
}

/** The refusal as an error; an auth one keeps no detail. */
function toApiError(status: number, errorData: ApiErrorBody | null): ApiError {
  const authFallback = AUTH_FALLBACK_MESSAGES[status];
  const error = new ApiError(
    status,
    errorData?.message ?? authFallback ?? `HTTP error! status: ${status}`,
    errorData?.code,
  );
  if (authFallback === undefined) {
    error.detail = errorData?.detail;
    error.limit = errorData?.limit;
  }
  return error;
}

/** Validate API data against the caller's schema (500 on a contract break). */
function parseApiData<T>(schema: z.ZodType<T>, data: unknown): T {
  const dataResult = schema.safeParse(data);
  if (!dataResult.success) {
    console.error("Data validation failed:", dataResult.error.issues);
    throw new ApiError(HTTP_STATUS.INTERNAL_SERVER_ERROR, ERR_INVALID_API_DATA);
  }
  return dataResult.data;
}

/** The `{success:false, error}` envelope as an `ApiError`. */
function envelopeError(json: unknown): ApiError {
  const errorResult = errorResponseSchema.safeParse(json);
  if (errorResult.success) {
    return new ApiError(
      HTTP_STATUS.BAD_REQUEST,
      errorResult.data.error.message,
      errorResult.data.error.code,
    );
  }
  return new ApiError(HTTP_STATUS.BAD_REQUEST, "API request failed");
}

/** Accepts both the wrapped {success, data} envelope and direct responses. */
export async function apiCall<T>(
  url: string,
  schema: z.ZodType<T>,
  options?: RequestInit,
): Promise<T> {
  const response = await fetchWithCredentials(url, options);
  await throwIfErrorResponse(response);
  return parseApiBody(response, schema);
}

/**
 * ``apiCall`` (GET) for an owner-only read whose 403 the caller shows itself,
 * e.g. as a "only the owner can…" note: the 401 login redirect stays, the 403
 * page redirect does not, so the page the reader is on stays open.
 */
export async function apiCallOwnerOnly<T>(
  url: string,
  schema: z.ZodType<T>,
): Promise<T> {
  const response = await fetchWithCredentials(url);
  await throwIfErrorResponse(response, false);
  return parseApiBody(response, schema);
}

async function parseApiBody<T>(
  response: Response,
  schema: z.ZodType<T>,
): Promise<T> {
  const json: unknown = await response.json();

  const responseResult = apiResponseSchema.safeParse(json);
  if (!responseResult.success) {
    return parseApiData(schema, json);
  }
  if (!responseResult.data.success) {
    throw envelopeError(json);
  }
  return parseApiData(schema, responseResult.data.data);
}

/**
 * Issue a request that expects no response body (DELETE → 204, POST → 204).
 *
 * Threads the same error-handling path as `apiCall` so callers get
 * `ApiError` with the server's status and message, but skips the JSON
 * parse step that would otherwise fail on a 204 No Content response.
 */
export async function apiCallNoContent(
  url: string,
  options?: RequestInit,
): Promise<void> {
  const response = await fetchWithCredentials(url, options);
  await throwIfErrorResponse(response);
}

/**
 * POST a multipart form (file upload) and validate the JSON reply.
 *
 * Unlike `apiCall` it sends no JSON `Content-Type`, so the browser sets the
 * multipart boundary; errors go through the same `ApiError` path.
 */
export async function apiUpload<T>(
  url: string,
  schema: z.ZodType<T>,
  form: FormData,
): Promise<T> {
  const response = await fetch(url, {
    method: "POST",
    body: form,
    credentials: "include",
  });
  await throwIfErrorResponse(response);
  return parseApiData(schema, await readJson(response));
}

/** The JSON body of an OK response; a body that is not JSON is a contract break (500). */
async function readJson(response: Response): Promise<unknown> {
  try {
    return (await response.json()) as unknown;
  } catch {
    throw new ApiError(HTTP_STATUS.INTERNAL_SERVER_ERROR, ERR_INVALID_API_DATA);
  }
}

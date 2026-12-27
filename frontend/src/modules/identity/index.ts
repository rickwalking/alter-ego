/**
 * `identity` — bounded-context public contract.
 *
 * Owns the frontend auth/session surface — JWT verification/decoding, the
 * HttpOnly access-token cookie helpers, login-redirect sanitization, and the
 * client-side `useAuth` session hook — relocated from `lib/` and `hooks/` in a
 * behavior-preserving pass. This barrel is the ONLY import surface for
 * cross-context and `app/` consumers; everything else under
 * `modules/identity/**` is internal. Thin re-export shims remain at the old
 * paths (`@/lib/jwt-auth`, `@/lib/auth-cookie`) as a safety net only (the
 * `@/hooks/use-auth` shim was removed — no importers).
 *
 * It also exposes the route-level guard surface (role constants + route-class
 * predicates + the access-token cookie name + the static-asset matcher) used by
 * `middleware.ts` and the admin route group, with a shim at
 * `@/constants/middleware`.
 *
 * NOTE: `lib/authenticated-fetch` and `lib/server-fetch` are the app-wide HTTP
 * client (not auth-specific) and intentionally stay in `lib/`.
 *
 * See `src/modules/README.md` for the public-contract convention.
 */

export type {
  AccessTokenPayload,
  AuthUser,
  ChangePasswordController,
  PasswordChangeErrorKey,
  PasswordChangeValues,
  UseAuthResult,
} from "./types";

export { verifyAccessToken, decodeJwtPayloadUnsafe } from "./lib/jwt-auth";
export { isLiveSession } from "./lib/live-session";

export {
  setAccessTokenCookie,
  clearAccessTokenCookie,
  isSecureRequest,
} from "./lib/auth-cookie";

export { sanitizeLoginRedirect } from "./lib/login-redirect";

export {
  ROLES,
  PUBLIC_ROUTES,
  COOKIE_ACCESS_TOKEN,
  STATIC_FILE_PATTERN,
  isPublicRoute,
  isAuthRoute,
  isAdminRoute,
  isDashboardRoute,
  isLegacyEditorRoute,
  isEditorDashboardRoute,
  isGuardedRoute,
  isStaticAsset,
} from "./guards";

export { useAuth } from "./hooks/use-auth";
export { useSignInRenewal } from "./hooks/use-sign-in-renewal";
export {
  PASSWORD_FIELD_NAMES,
  useChangePassword,
} from "./hooks/use-change-password";

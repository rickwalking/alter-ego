import type { SupportedLocale } from "@/i18n/config";

/** Public App Router paths (no authentication required). */
export const PUBLIC_ROUTE_PATHS = {
  HOME: "/",
  BLOG: "/blog",
  BLOG_POST: (id: string) => `/blog/${id}`,
  CAROUSELS: "/carousels",
  CAROUSEL_VIEWER: (id: string) => `/carousels/${id}`,
  CHAT: "/chat",
  /** Pick a service and continue to the scheduler. */
  BOOK: "/book",
  /** The page for agencies: steps, terms and a sample deliverable. */
  PARTNERS: "/partners",
  /** The privacy policy in Portuguese. */
  PRIVACY: "/privacidade",
  /** The privacy policy in English. */
  PRIVACY_EN: "/privacy",
  /** An invited person sets their studio up here; the token follows the `#`. */
  INVITATION: "/convite",
  LOGIN: "/login",
  /**
   * Session-expired logout handler. Must NOT live under `/api`: nginx proxies
   * every `/api/*` request to FastAPI, so a Next route there never runs in prod
   *.
   */
  LOGOUT: "/auth/logout",
} as const;

/** The privacy policy to link from a page in each language. */
export const PRIVACY_POLICY_PATHS: Record<SupportedLocale, string> = {
  en: PUBLIC_ROUTE_PATHS.PRIVACY_EN,
  pt: PUBLIC_ROUTE_PATHS.PRIVACY,
};

/** Where a signed-in user without the needed role is sent. */
export const FORBIDDEN_PATH = "/403";
/** The same page, for the people of a company the owner paused. */
export const PAUSED_PATH = `${FORBIDDEN_PATH}?reason=paused`;

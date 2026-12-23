/** Public App Router paths (no authentication required). */
export const PUBLIC_ROUTE_PATHS = {
  HOME: "/",
  BLOG: "/blog",
  BLOG_POST: (id: string) => `/blog/${id}`,
  CAROUSELS: "/carousels",
  CAROUSEL_VIEWER: (id: string) => `/carousels/${id}`,
  CHAT: "/chat",
  /** The privacy policy (Portuguese only), linked from the marketing footer. */
  PRIVACY: "/privacidade",
  LOGIN: "/login",
  /**
   * Session-expired logout handler. Must NOT live under `/api`: nginx proxies
   * every `/api/*` request to FastAPI, so a Next route there never runs in prod
   *.
   */
  LOGOUT: "/auth/logout",
} as const;

/** Where a signed-in user without the needed role is sent. */
export const FORBIDDEN_PATH = "/403";

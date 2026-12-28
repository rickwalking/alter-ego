/**
 * Content-Security-Policy — the SINGLE authoritative definition.
 *
 * next.config.ts consumes `buildContentSecurityPolicy`; nginx sets no CSP and
 * must stay silent (guarded by csp.test.ts). The `http://localhost:8000`
 * img-src entry exists only so `next dev` can render images served by the
 * local backend — it is a development artifact and never ships to production.
 *
 * Scope note: the `img-src https:` wildcard is deliberately
 * unchanged — tightening it is a separate decision, out of scope here.
 */

export const CSP_DEV_BACKEND_IMG_SOURCE = "http://localhost:8000";

const CSP_IMG_SRC_BASE = "img-src 'self' data: blob: https:";

/** Third-party scripts the pages load, and where those scripts report to. */
const ANALYTICS_SCRIPTS =
  "https://va.vercel-scripts.com https://static.cloudflareinsights.com";
const ANALYTICS_REPORTS =
  "https://vitals.vercel-insights.com https://cloudflareinsights.com";

/** React's development build needs `eval`; the production one must not have it. */
const SCRIPT_SRC_PRODUCTION = `script-src 'self' 'unsafe-inline' ${ANALYTICS_SCRIPTS}`;
const SCRIPT_SRC_DEVELOPMENT = `script-src 'self' 'unsafe-eval' 'unsafe-inline' ${ANALYTICS_SCRIPTS}`;

/**
 * Where a page may send data. In production only this site and the analytics
 * services, so an injected script cannot post what it reads to another host.
 */
const CONNECT_SRC_PRODUCTION = `connect-src 'self' ${ANALYTICS_REPORTS}`;
const CONNECT_SRC_DEVELOPMENT = "connect-src 'self' ws: wss: http: https:";

/** The fonts a person chooses for a slide: their stylesheets and their files. */
const SLIDE_FONT_STYLES = "https://fonts.googleapis.com";
const SLIDE_FONT_FILES = "https://fonts.gstatic.com";
const STYLE_SRC = `style-src 'self' 'unsafe-inline' ${SLIDE_FONT_STYLES}`;

const CSP_DIRECTIVES_AFTER_IMG: readonly string[] = [
  `font-src 'self' ${SLIDE_FONT_FILES}`,
  "object-src 'none'",
  "frame-ancestors 'none'",
  "base-uri 'self'",
  "form-action 'self'",
];

export function buildContentSecurityPolicy(isProduction: boolean): string {
  const imgSrc = isProduction
    ? CSP_IMG_SRC_BASE
    : `${CSP_IMG_SRC_BASE} ${CSP_DEV_BACKEND_IMG_SOURCE}`;
  const directives = [
    "default-src 'self'",
    isProduction ? SCRIPT_SRC_PRODUCTION : SCRIPT_SRC_DEVELOPMENT,
    STYLE_SRC,
    imgSrc,
    isProduction ? CONNECT_SRC_PRODUCTION : CONNECT_SRC_DEVELOPMENT,
    ...CSP_DIRECTIVES_AFTER_IMG,
  ];
  return `${directives.join("; ")};`;
}

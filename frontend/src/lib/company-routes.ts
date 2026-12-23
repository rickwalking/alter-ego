import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";

/** Pages of the personal site and chat, turned off on a company deployment. */
const OFF_PAGES = [
  PUBLIC_ROUTE_PATHS.BLOG,
  PUBLIC_ROUTE_PATHS.CAROUSELS,
  PUBLIC_ROUTE_PATHS.CHAT,
  PUBLIC_ROUTE_PATHS.PRIVACY,
  DASHBOARD_ROUTES.CHAT,
  DASHBOARD_ROUTES.BLOG_POSTS,
] as const;

const SITEMAP_PATH = "/sitemap.xml";

/** The files of the personal site in `public/`. */
const PERSONAL_FILES =
  /^\/(about-pedro|carousel-|gemma4-|hero-ai-assistant|redesign)/;

/** Whether a company deployment links to a dashboard page. */
export function isCompanyPage(pathname: string): boolean {
  return !OFF_PAGES.some(
    (page) => pathname === page || pathname.startsWith(`${page}/`),
  );
}

/**
 * What a company deployment does with a path: `studio` sends it to the create
 * screen, `missing` answers not found, null serves it as usual.
 */
export function companyRoute(pathname: string): "studio" | "missing" | null {
  if (pathname === SITEMAP_PATH || PERSONAL_FILES.test(pathname)) {
    return "missing";
  }
  const home = pathname === PUBLIC_ROUTE_PATHS.HOME;
  return home || !isCompanyPage(pathname) ? "studio" : null;
}

import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { FORBIDDEN_PATH, PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";

/**
 * The pages a company deployment has, each with the pages under it. Everything
 * else is the personal site, its chat and blog, or the publishing calendar, so a
 * new page stays off a company deployment until it is added here.
 */
const COMPANY_PAGES = [
  PUBLIC_ROUTE_PATHS.LOGIN,
  PUBLIC_ROUTE_PATHS.LOGOUT,
  "/auth/login",
  FORBIDDEN_PATH,
  "/admin/users",
  DASHBOARD_ROUTES.MEET_THE_TEAM,
  DASHBOARD_ROUTES.CREATE,
  DASHBOARD_ROUTES.WORKFLOW,
  DASHBOARD_ROUTES.QUEUE,
  DASHBOARD_ROUTES.RUBRICS,
  DASHBOARD_ROUTES.PERSONAS,
  DASHBOARD_ROUTES.PALETTES,
  DASHBOARD_ROUTES.KNOWLEDGE,
  DASHBOARD_ROUTES.ANALYTICS,
  DASHBOARD_ROUTES.ACCOUNT_PASSWORD,
] as const;

/** The files it has, by exact name. */
const COMPANY_FILES =
  /^\/(robots\.txt|company-icon\.svg|seguros-de-vida-mark\.svg|studio-team\/\w+\.webp|slide-designs\/[\w-]+\.webp|business-profiles\/[\w-]+\/\w+\.webp)$/;

/**
 * The pages of a company the personal installation serves. The others show the
 * owner's own material, or lists that do not say whose a row is.
 */
const SERVED_COMPANY_PAGES = [
  DASHBOARD_ROUTES.MEET_THE_TEAM,
  DASHBOARD_ROUTES.CREATE,
  DASHBOARD_ROUTES.WORKFLOW,
  DASHBOARD_ROUTES.STUDIO,
  DASHBOARD_ROUTES.INSTAGRAM,
  DASHBOARD_ROUTES.RUBRICS,
  DASHBOARD_ROUTES.KNOWLEDGE,
  DASHBOARD_ROUTES.ACCOUNT_PASSWORD,
] as const;

/** A file, or a path with encoded characters: no page here has either. */
function isFileOrEncoded(pathname: string): boolean {
  const name = pathname.slice(pathname.lastIndexOf("/"));
  return name.includes(".") || pathname.includes("%");
}

function isUnder(pathname: string, page: string): boolean {
  return pathname === page || pathname.startsWith(`${page}/`);
}

/** Whether a company the personal installation serves has a page. */
export function isServedCompanyPage(pathname: string): boolean {
  return SERVED_COMPANY_PAGES.some((page) => isUnder(pathname, page));
}

/** The pages of the studio's own address that need no session. */
const STUDIO_OPEN_PAGES = [
  PUBLIC_ROUTE_PATHS.LOGOUT,
  "/auth/login",
  FORBIDDEN_PATH,
  PUBLIC_ROUTE_PATHS.INVITATION,
] as const;

/**
 * What the studio's own address does with a path: `open` serves it to everyone,
 * `guarded` asks who is signed in, `missing` answers not found, and `studio`
 * leads to the create screen. A new page stays off it until it is added here.
 */
export function studioHostRoute(
  pathname: string,
): "open" | "guarded" | "missing" | "studio" {
  if (isFileOrEncoded(pathname)) {
    return COMPANY_FILES.test(pathname) ? "open" : "missing";
  }
  if (STUDIO_OPEN_PAGES.some((page) => isUnder(pathname, page))) {
    return "open";
  }
  const guarded =
    isUnder(pathname, PUBLIC_ROUTE_PATHS.LOGIN) ||
    isServedCompanyPage(pathname);
  return guarded ? "guarded" : "studio";
}

/** Whether a company deployment has a page. */
export function isCompanyPage(pathname: string): boolean {
  return (
    pathname === DASHBOARD_ROUTES.HOME ||
    COMPANY_PAGES.some((page) => isUnder(pathname, page))
  );
}

/**
 * What a company deployment does with a path: null serves it, `missing` answers
 * not found (a file it does not have, or an encoded path), `studio` leads to the create screen.
 */
export function companyRoute(pathname: string): "studio" | "missing" | null {
  if (isFileOrEncoded(pathname)) {
    return COMPANY_FILES.test(pathname) ? null : "missing";
  }
  return isCompanyPage(pathname) ? null : "studio";
}

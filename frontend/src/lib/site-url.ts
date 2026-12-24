import { SITE_URL } from "@/constants/api";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";

/** The production address of a public path, as search engines should keep it. */
export function siteUrl(path: string): string {
  return path === PUBLIC_ROUTE_PATHS.HOME ? SITE_URL : `${SITE_URL}${path}`;
}

import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";

const RETURN_KEY = "linkedin-return";
const LINKEDIN = "https://www.linkedin.com/";

/** Remember this page and go to LinkedIn, and to no other place. */
export function goToLinkedIn(address: string): void {
  if (!address.startsWith(LINKEDIN)) {
    throw new Error(address);
  }
  const { pathname, search } = window.location;
  window.sessionStorage.setItem(RETURN_KEY, `${pathname}${search}`);
  window.location.assign(address);
}

/** The page the person left, or the list of carousels. */
export function pageLeftForLinkedIn(): string {
  const page = window.sessionStorage.getItem(RETURN_KEY) ?? "";
  return page.startsWith(`${DASHBOARD_ROUTES.CREATE}/`)
    ? page
    : DASHBOARD_ROUTES.CREATE;
}

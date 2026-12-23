import {
  COMPANY_COOKIE,
  COMPANY_COOKIE_MAX_AGE,
} from "@/constants/studio-company";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";

/** The company the browser would send with the next request, or null. */
export function storedCompany(): string | null {
  const prefix = `${COMPANY_COOKIE}=`;
  const entry = document.cookie
    .split("; ")
    .find((part) => part.startsWith(prefix) && part !== prefix);
  return entry?.slice(prefix.length) ?? null;
}

/** Remember the chosen company; null goes back to the personal studio. */
export function storeCompany(company: string | null): void {
  const age = company ? COMPANY_COOKIE_MAX_AGE : 0;
  document.cookie = `${COMPANY_COOKIE}=${company ?? ""}; path=/; max-age=${age}; SameSite=Lax`;
}

/** Load the first page of the chosen company, with nothing kept from the other. */
export function openStudio(company: string | null): void {
  storeCompany(company);
  window.location.assign(
    company ? DASHBOARD_ROUTES.CREATE : DASHBOARD_ROUTES.HOME,
  );
}

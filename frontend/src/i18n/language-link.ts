import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";
import type { SupportedLocale } from "./config";
import { isSupportedLocale } from "./locale";

const LANGUAGE_PARAM = "lang";

/**
 * The pages where `?lang=` chooses the interface language. On a blog post or a
 * carousel the same parameter chooses the language of the content instead.
 */
const LANGUAGE_LINK_PATHS: ReadonlySet<string> = new Set([
  PUBLIC_ROUTE_PATHS.HOME,
  PUBLIC_ROUTE_PATHS.PARTNERS,
  PUBLIC_ROUTE_PATHS.BOOK,
]);

/** The interface language an address asks for, or null. */
export function linkedLocale(
  url: Pick<URL, "pathname" | "searchParams">,
): SupportedLocale | null {
  if (!LANGUAGE_LINK_PATHS.has(url.pathname)) {
    return null;
  }
  const value = url.searchParams.get(LANGUAGE_PARAM) ?? undefined;
  return isSupportedLocale(value) ? value : null;
}

/** The address without its interface language, or null when it has none. */
export function withoutLanguageParam(address: URL): string | null {
  const url = new URL(address);
  if (
    !LANGUAGE_LINK_PATHS.has(url.pathname) ||
    !url.searchParams.has(LANGUAGE_PARAM)
  ) {
    return null;
  }
  url.searchParams.delete(LANGUAGE_PARAM);
  return `${url.pathname}${url.search}${url.hash}`;
}

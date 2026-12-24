import type { AbstractIntlMessages } from "next-intl";
import { getRequestConfig } from "next-intl/server";
import { isPersonalPage } from "@/lib/studio-company";
import { companyMessages } from "./company-messages";
import type { SupportedLocale } from "./config";
import { isSupportedLocale } from "./locale";
import { getRequestLocale } from "./request-locale";

interface MessageFile {
  default: AbstractIntlMessages;
}

/** The interface text of the personal site and studio, or of a company's studio. */
export async function loadMessages(
  locale: SupportedLocale,
  personal: boolean,
): Promise<AbstractIntlMessages> {
  const base = (await import(`./locales/${locale}.json`)) as MessageFile;
  if (personal) {
    return base.default;
  }
  const company = (await import(
    `./locales/company/${locale}.json`
  )) as MessageFile;
  return companyMessages(base.default, company.default);
}

/**
 * The messages of one request. An explicit supported locale, passed as
 * `getTranslations({ locale })` (each privacy policy), wins
 * over the visitor's locale (cookie, then Accept-Language).
 */
export default getRequestConfig(async ({ locale: explicit }) => {
  const locale: SupportedLocale = isSupportedLocale(explicit)
    ? explicit
    : await getRequestLocale();

  return {
    locale,
    messages: await loadMessages(locale, await isPersonalPage()),
  };
});

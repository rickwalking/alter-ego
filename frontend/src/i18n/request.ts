import type { AbstractIntlMessages } from "next-intl";
import { getRequestConfig } from "next-intl/server";
import { isPersonalDeployment } from "@/lib/deployment";
import { companyMessages } from "./company-messages";
import type { SupportedLocale } from "./config";
import { isSupportedLocale } from "./locale";
import { getRequestLocale } from "./request-locale";

interface MessageFile {
  default: AbstractIntlMessages;
}

async function loadMessages(
  locale: SupportedLocale,
): Promise<AbstractIntlMessages> {
  const base = (await import(`./locales/${locale}.json`)) as MessageFile;
  if (isPersonalDeployment()) {
    return base.default;
  }
  const company = (await import(
    `./locales/company/${locale}.json`
  )) as MessageFile;
  return companyMessages(base.default, company.default);
}

/**
 * The messages of one request. An explicit supported locale, passed as
 * `getTranslations({ locale })` (the Portuguese-only privacy policy), wins
 * over the visitor's locale (cookie, then Accept-Language).
 */
export default getRequestConfig(async ({ locale: explicit }) => {
  const locale: SupportedLocale = isSupportedLocale(explicit)
    ? explicit
    : await getRequestLocale();

  return { locale, messages: await loadMessages(locale) };
});

import type { Translator } from "@/app/(public)/(marketing)/types";
import type { SupportedLocale } from "@/i18n/config";

export interface PartnersViewProps {
  t: Translator;
  locale: SupportedLocale;
  /** The footer's translator. */
  home: Translator;
}

export interface PartnersSectionProps {
  t: Translator;
}

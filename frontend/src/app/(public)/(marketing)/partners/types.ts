import type { Translator } from "@/app/(public)/(marketing)/types";
import type { SupportedLocale } from "@/i18n/config";

export interface PartnersViewProps {
  t: Translator;
  locale: SupportedLocale;
  privacyLabel: string;
}

export interface PartnersSectionProps {
  t: Translator;
}

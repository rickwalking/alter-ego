import type { ServiceChoice } from "@/constants/service-catalog";
import type { SupportedLocale } from "@/i18n/config";
import type { Translator } from "@/app/(public)/(marketing)/types";

export interface ServiceCardProps {
  name: string;
  summary: string;
  price: string | null;
  href: string;
  /** The "Selected" label of the chosen service, null for the others. */
  selectedLabel: string | null;
}

export interface ServicePickerProps {
  t: Translator;
  services: Translator;
  choice: ServiceChoice;
  locale: string;
}

export interface BookingViewProps {
  t: Translator;
  services: Translator;
  choice: ServiceChoice;
  locale: SupportedLocale;
  schedulerHref: string | null;
  /** The footer's translator. */
  home: Translator;
}

export interface BookingNextStepProps {
  t: Translator;
  serviceName: string;
  schedulerHref: string | null;
  privacyPath: string;
}

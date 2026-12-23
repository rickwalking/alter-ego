import { getTranslations } from "next-intl/server";
import { MarketingFooter } from "@/app/(public)/(marketing)/marketing-footer";
import { PRIVACY_POLICY_PATHS } from "@/constants/public-routes";
import { getRequestLocale } from "@/i18n/request-locale";
import { schedulerLink, selectedService } from "@/lib/booking";
import { BookingNextStep } from "./booking-next-step";
import { ServicePicker } from "./service-picker";
import type { BookingViewProps } from "./types";

/** What the booking page shows for the `service` of its address. */
export async function loadBooking(
  service: string | string[] | undefined,
): Promise<BookingViewProps> {
  const choice = selectedService(service);
  const [locale, t, services, home] = await Promise.all([
    getRequestLocale(),
    getTranslations("booking"),
    getTranslations("services"),
    getTranslations("home"),
  ]);
  return {
    t,
    services,
    choice,
    locale,
    schedulerHref: schedulerLink(choice),
    privacyLabel: home("footer.privacy"),
  };
}

/** The booking page: the services, the way to book and the marketing footer. */
export function BookingView({
  t,
  services,
  choice,
  locale,
  schedulerHref,
  privacyLabel,
}: Readonly<BookingViewProps>): React.ReactElement {
  return (
    <>
      <div className="mx-auto max-w-[900px] break-words px-6 py-16 text-base leading-relaxed">
        <h1 className="text-4xl font-extrabold tracking-tight text-text-primary sm:text-5xl">
          {t("title")}
        </h1>
        <p className="mt-4 max-w-[65ch] text-lg text-text-muted">
          {t("intro")}
        </p>
        <ServicePicker
          t={t}
          services={services}
          choice={choice}
          locale={locale}
        />
        <BookingNextStep
          t={t}
          serviceName={services(`items.${choice}.name`)}
          schedulerHref={schedulerHref}
          privacyPath={PRIVACY_POLICY_PATHS[locale]}
        />
      </div>
      <MarketingFooter privacyLabel={privacyLabel} locale={locale} />
    </>
  );
}

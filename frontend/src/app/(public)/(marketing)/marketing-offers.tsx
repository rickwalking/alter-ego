import Link from "next/link";
import { MarketingSection } from "@/app/(public)/(marketing)/marketing-section";
import type { MarketingOffersProps } from "@/app/(public)/(marketing)/types";
import { HOME_SECTION } from "@/constants/home-sections";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";
import {
  AGENCY_SERVICE,
  SERVICE_CATALOG,
  type Service,
} from "@/constants/service-catalog";
import { servicePriceText } from "@/lib/service-price";

const OFFERS = SERVICE_CATALOG.filter(({ id }) => id !== AGENCY_SERVICE);

function OfferCard({
  service,
  t,
  services,
  locale,
}: Readonly<MarketingOffersProps & { service: Service }>): React.ReactElement {
  const nameId = `offer-${service.id}`;
  const bookId = `${nameId}-book`;
  return (
    <li className="flex min-w-0 flex-col gap-3 rounded-lg border border-neon-card-border bg-bg-card p-6">
      <h3 id={nameId} className="text-lg font-bold text-text-primary">
        {services(`items.${service.id}.name`)}
      </h3>
      <p className="font-semibold text-neon-cyan">
        {servicePriceText(services, service, locale)}
      </p>
      <p className="mb-3 text-sm leading-relaxed text-text-muted">
        {services(`items.${service.id}.summary`)}
      </p>
      <Link
        id={bookId}
        href={service.bookingPath}
        aria-labelledby={`${bookId} ${nameId}`}
        className="landing-cta-ghost mt-auto justify-center px-4"
      >
        {t("bookCall")}
      </Link>
    </li>
  );
}

/** The services with a published price, and the way to the page for agencies. */
export function MarketingOffers(
  props: Readonly<MarketingOffersProps>,
): React.ReactElement {
  const { t } = props;
  return (
    <MarketingSection id={HOME_SECTION.SERVICES} title={t("offers.title")}>
      <ul
        className="grid list-none grid-cols-1 gap-6 p-0 min-[900px]:grid-cols-3"
        data-testid="offer-grid"
      >
        {OFFERS.map((service) => (
          <OfferCard key={service.id} service={service} {...props} />
        ))}
      </ul>
      <Link
        href={PUBLIC_ROUTE_PATHS.PARTNERS}
        className="landing-card-link mt-6 flex min-w-0 items-center justify-between gap-6 rounded-lg border border-neon-card-border bg-bg-surface p-6 text-inherit no-underline transition-all duration-300 hover:border-neon-card-hover-border"
        data-testid="agencies-card"
      >
        <span className="min-w-0">
          <span className="block text-lg font-bold text-text-primary">
            {t("offers.agencies.title")}
          </span>
          <span className="mt-1 block text-sm leading-relaxed text-text-muted">
            {t("offers.agencies.description")}
          </span>
        </span>
        <span aria-hidden="true" className="shrink-0 text-xl text-neon-cyan">
          →
        </span>
      </Link>
    </MarketingSection>
  );
}

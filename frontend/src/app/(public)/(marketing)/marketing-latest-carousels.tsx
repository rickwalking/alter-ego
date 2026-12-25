import Link from "next/link";
import { CarouselCard } from "@/app/(public)/carousels/carousel-card";
import { carouselCardLabels } from "@/app/(public)/carousels/carousel-card-labels";
import { MarketingSection } from "@/app/(public)/(marketing)/marketing-section";
import type { MarketingLatestCarouselsProps } from "@/app/(public)/(marketing)/types";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";

/** The newest carousels and the way to all of them; nothing when there are none. */
export function MarketingLatestCarousels({
  t,
  tc,
  carousels,
  locale,
}: Readonly<MarketingLatestCarouselsProps>): React.ReactElement | null {
  if (carousels.length === 0) return null;

  return (
    <MarketingSection title={t("carousels.title")} testId="latest-carousels">
      <ul className="grid list-none grid-cols-1 gap-6 p-0 min-[700px]:grid-cols-3">
        {carousels.map((card) => (
          <li key={card.id} className="min-w-0">
            <CarouselCard
              card={card}
              locale={locale}
              labels={carouselCardLabels(tc, card)}
              heading="h3"
              showLanguage={false}
            />
          </li>
        ))}
      </ul>
      <Link
        href={PUBLIC_ROUTE_PATHS.CAROUSELS}
        className="landing-cta-ghost mt-8"
      >
        {t("carousels.seeAll")}
      </Link>
    </MarketingSection>
  );
}

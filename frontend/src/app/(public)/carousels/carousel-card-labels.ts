import type { getTranslations } from "next-intl/server";
import type { CarouselCardLabels } from "@/app/(public)/carousels/carousel-card";
import type { PublicCarouselCard } from "@/lib/public-carousels";

/** The texts of one card, from a translator of the `carousels` messages. */
export function carouselCardLabels(
  t: Awaited<ReturnType<typeof getTranslations>>,
  { title, slideCount }: PublicCarouselCard,
): CarouselCardLabels {
  return {
    slides: t("slideCount", { count: slideCount ?? 0 }),
    open: t("openCarousel", { title }),
    view: t("viewCarousel"),
    coverAlt: t("coverAlt", { title }),
  };
}

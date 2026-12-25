import { HOME_FEED_OPTIONS } from "@/constants/server-fetch";
import type { SupportedLocale } from "@/i18n/config";
import {
  buildPublicCarouselCards,
  type PublicCarouselCard,
} from "@/lib/public-carousels";
import { fetchPublicCarousels } from "@/lib/server-fetch";

const LATEST_CAROUSELS_LIMIT = 3;

/**
 * The newest carousels, from the feed of the carousels page and in its order.
 * An unavailable or slow feed reads as an empty one.
 */
export async function loadLatestCarousels(
  locale: SupportedLocale,
  untitled: string,
): Promise<PublicCarouselCard[]> {
  const feed = await fetchPublicCarousels(
    LATEST_CAROUSELS_LIMIT,
    0,
    HOME_FEED_OPTIONS,
  );
  return buildPublicCarouselCards(feed.items, locale, untitled);
}

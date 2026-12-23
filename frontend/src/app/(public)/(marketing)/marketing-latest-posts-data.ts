import { cardLocale } from "@/app/(public)/(marketing)/marketing-helpers";
import { buildPublicBlogCards } from "@/lib/public-blog-cards";
import {
  fetchCompletedProjects,
  fetchPublicBlogPosts,
} from "@/lib/server-fetch";
import { SERVER_FETCH } from "@/constants/server-fetch";
import type { NeonBlogPostCardProps } from "@/schemas/neon-blog-post-card";

const LATEST_POSTS_LIMIT = 5;
const CAROUSEL_COPY_LIMIT = 20;
const FEED_OPTIONS = {
  cache: "no-store",
  timeoutMs: SERVER_FETCH.HOME_FEED_TIMEOUT_MS,
} as const;

export interface LandingFeeds {
  cards: NeonBlogPostCardProps[];
  carouselTotal: number;
}

/**
 * Landing data: "Latest Posts" cards come from the published-only public
 * blog feed (the /blog list source); public carousels only enrich those
 * cards with localized copy and give the stats their total. Each feed has its
 * own time limit, so a backend that hangs reads as an unavailable feed.
 */
export async function loadLandingFeeds(locale: string): Promise<LandingFeeds> {
  const [publicFeed, carouselFeed] = await Promise.all([
    fetchPublicBlogPosts(LATEST_POSTS_LIMIT, 0, FEED_OPTIONS),
    fetchCompletedProjects(CAROUSEL_COPY_LIMIT, FEED_OPTIONS),
  ]);
  return {
    cards: buildPublicBlogCards({
      publicFeed,
      carouselFeed,
      locale: cardLocale(locale),
    }),
    carouselTotal: carouselFeed.total,
  };
}

import {
  FeaturedPostCard,
  SecondaryPostLink,
} from "@/app/(public)/(marketing)/marketing-post-cards";
import { MarketingSection } from "@/app/(public)/(marketing)/marketing-section";
import type { MarketingLatestPostsProps } from "@/app/(public)/(marketing)/types";

/** The latest published posts; nothing at all when there are none to show. */
export function MarketingLatestPosts({
  t,
  tb,
  cards,
  locale,
}: Readonly<MarketingLatestPostsProps>): React.ReactElement | null {
  const titled = cards.map((card) => ({
    ...card,
    title: card.title || tb("untitledPost"),
  }));
  const featured = titled[0];
  if (featured === undefined) return null;

  return (
    <MarketingSection
      title={t("posts.title")}
      intro={t("posts.subtitle")}
      testId="latest-posts"
    >
      <div className="grid grid-cols-[1.3fr_0.7fr] gap-6 min-w-0 max-[900px]:grid-cols-1">
        <FeaturedPostCard card={featured} locale={locale} />

        <div className="flex min-w-0 flex-col gap-3">
          {titled.slice(1, 5).map((card) => (
            <SecondaryPostLink key={card.id} card={card} locale={locale} />
          ))}
        </div>
      </div>
    </MarketingSection>
  );
}

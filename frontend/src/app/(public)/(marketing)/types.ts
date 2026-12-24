import type { ReactNode } from "react";
import type { getTranslations } from "next-intl/server";
import type { HomeSection } from "@/constants/home-sections";
import type { SupportedLocale } from "@/i18n/config";
import type { PublicCarouselCard } from "@/lib/public-carousels";
import type { NeonBlogPostCardProps } from "@/schemas/neon-blog-post-card";

export type Translator = Awaited<ReturnType<typeof getTranslations>>;

export interface PrivacyPolicyProps {
  t: Translator;
  home: Translator;
  locale: SupportedLocale;
}

export interface MarketingFooterProps {
  /** A translator of the `home` messages, in the language of the page. */
  t: Translator;
  locale: SupportedLocale;
}

export interface MarketingSectionProps {
  /** Set when other pages link to the section. */
  id?: HomeSection;
  title: string;
  intro?: string;
  testId?: string;
  children: ReactNode;
}

export interface MarketingSectionTextProps {
  /** A translator of the `home` messages. */
  t: Translator;
}

export interface MarketingOffersProps extends MarketingSectionTextProps {
  /** A translator of the `services` messages. */
  services: Translator;
  locale: SupportedLocale;
}

export interface HomeViewProps extends MarketingOffersProps {
  /** A translator of the `blog` messages. */
  tb: Translator;
  cards: NeonBlogPostCardProps[];
  /** A translator of the `carousels` messages. */
  tc: Translator;
  carousels: PublicCarouselCard[];
}

export interface MarketingLatestCarouselsProps extends MarketingSectionTextProps {
  /** A translator of the `carousels` messages. */
  tc: Translator;
  carousels: PublicCarouselCard[];
  locale: SupportedLocale;
}

export interface MarketingLatestPostsProps extends MarketingSectionTextProps {
  /** A translator of the `blog` messages. */
  tb: Translator;
  cards: NeonBlogPostCardProps[];
  locale: string;
}

export interface MarketingPostProps {
  card: NeonBlogPostCardProps;
  locale: string;
}

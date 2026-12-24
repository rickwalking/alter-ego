import { getTranslations } from "next-intl/server";
import { MarketingAbout } from "@/app/(public)/(marketing)/marketing-about";
import {
  MarketingCapabilities,
  MarketingTechnologies,
} from "@/app/(public)/(marketing)/marketing-capabilities";
import { MarketingClosing } from "@/app/(public)/(marketing)/marketing-closing";
import { ParticleBackground } from "@/components/particle-background";
import { MarketingFooter } from "@/app/(public)/(marketing)/marketing-footer";
import { MarketingHero } from "@/app/(public)/(marketing)/marketing-hero";
import { MarketingLatestPosts } from "@/app/(public)/(marketing)/marketing-latest-posts";
import { loadLatestPostCards } from "@/app/(public)/(marketing)/marketing-latest-posts-data";
import { MarketingOffers } from "@/app/(public)/(marketing)/marketing-offers";
import type { HomeViewProps } from "@/app/(public)/(marketing)/types";
import { MarketingWork } from "@/app/(public)/(marketing)/marketing-work";
import { getRequestLocale } from "@/i18n/request-locale";

/** What the homepage shows. Only the latest posts come from the backend. */
export async function loadHome(): Promise<HomeViewProps> {
  const [t, services, tb, locale] = await Promise.all([
    getTranslations("home"),
    getTranslations("services"),
    getTranslations("blog"),
    getRequestLocale(),
  ]);
  return { t, services, tb, locale, cards: await loadLatestPostCards(locale) };
}

/** What I offer, what I can build, my own projects and the way to book. */
export function HomeView({
  t,
  services,
  tb,
  locale,
  cards,
}: Readonly<HomeViewProps>): React.ReactElement {
  return (
    <>
      <ParticleBackground />
      <MarketingHero t={t} />
      <MarketingOffers t={t} services={services} locale={locale} />
      <MarketingCapabilities t={t} />
      <MarketingTechnologies t={t} />
      <MarketingWork t={t} />
      <MarketingLatestPosts t={t} tb={tb} cards={cards} locale={locale} />
      <MarketingAbout t={t} />
      <MarketingClosing t={t} />
      <MarketingFooter t={t} locale={locale} />
    </>
  );
}

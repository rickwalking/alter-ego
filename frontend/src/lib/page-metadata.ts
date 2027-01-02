import type { Metadata } from "next";
import type { ReactNode } from "react";
import { getTranslations } from "next-intl/server";
import {
  LINK_PREVIEW_IMAGES,
  LINK_PREVIEW_SIZE,
  OG_LOCALES,
} from "@/constants/site-metadata";
import type { SupportedLocale } from "@/i18n/config";
import { getRequestLocale } from "@/i18n/request-locale";
import { siteUrl } from "@/lib/site-url";
import { isPersonalPage } from "@/lib/studio-company";

const PAGE_TITLES_NAMESPACE = "pageTitles";
const SITE_SUFFIX_KEY = "suffix";
const TITLE_SEPARATOR = " · ";
const OG_TYPE_WEBSITE = "website";

const TWITTER_CARD_LARGE_IMAGE = "summary_large_image";

/** The description of a page without its own: what the homepage says I do. */
export async function siteDescription(): Promise<string> {
  if (await isPersonalPage()) {
    const home = await getTranslations("home");
    return home("hero.subtitle");
  }
  const t = await getTranslations("common");
  return t("tagline");
}

/** A page whose `<title>` is defined in the `pageTitles` messages. */
export type PageTitleKey =
  | "home"
  | "blog"
  | "carousels"
  | "carouselNotFound"
  | "login"
  | "forbidden"
  | "notFound"
  | "dashboard"
  | "meetTheTeam"
  | "calendar"
  | "rubrics"
  | "palettes"
  | "personas"
  | "knowledge"
  | "instagram"
  | "workflow"
  | "queue"
  | "blogPosts"
  | "analytics"
  | "createCarousel"
  | "adminUsers"
  | "companies"
  | "invitation"
  | "studio"
  | "changePassword"
  | "privacy"
  | "book"
  | "partners";

/** "<Page> · Pedro Marins" (a company deployment has its own suffix), in the page's language or the interface's. */
async function pageTitle(
  key: PageTitleKey,
  locale?: SupportedLocale,
): Promise<string> {
  const t = await (locale
    ? getTranslations({ locale, namespace: PAGE_TITLES_NAMESPACE })
    : getTranslations(PAGE_TITLES_NAMESPACE));
  return `${t(key)}${TITLE_SEPARATOR}${t(SITE_SUFFIX_KEY)}`;
}

/**
 * "<Page> · Pedro Marins" in the interface language, as title and og:title.
 * Next.js replaces the parent's whole `openGraph` with the page's, so this one
 * is complete: og:type, and og:description (the page's description, or the
 * site description the root layout sets).
 */
export async function pageMetadata(
  key: PageTitleKey,
  description?: string,
): Promise<Metadata> {
  const title = await pageTitle(key);
  if (!description) {
    return {
      title,
      openGraph: {
        title,
        description: await siteDescription(),
        type: OG_TYPE_WEBSITE,
      },
    };
  }
  return {
    title,
    description,
    openGraph: { title, description, type: OG_TYPE_WEBSITE },
  };
}

/** A page of the public site that people share. */
interface SharedPage {
  key: PageTitleKey;
  path: string;
  description: string;
  /** Only for a page written in one language. */
  locale?: SupportedLocale;
}

/**
 * The metadata of a page that people share: title, description, preview image
 * in the page's language, and the address without `lang` or `service`. There
 * is no og:url: a network that follows it would read the page again without
 * `lang`, and show a Portuguese link in English.
 */
export async function sharedPageMetadata({
  key,
  path,
  description,
  locale: only,
}: SharedPage): Promise<Metadata> {
  const locale = only ?? (await getRequestLocale());
  const title = await pageTitle(key, only);
  const alt = await pageTitle("home", only);
  const url = siteUrl(LINK_PREVIEW_IMAGES[locale]);
  const images = [{ url, ...LINK_PREVIEW_SIZE, alt }];
  return {
    title,
    description,
    alternates: { canonical: siteUrl(path) },
    openGraph: {
      title,
      description,
      type: OG_TYPE_WEBSITE,
      locale: OG_LOCALES[locale],
      images,
    },
    twitter: { card: TWITTER_CARD_LARGE_IMAGE, title, description, images },
  };
}

/** A layout that only exists to give a client page its metadata. */
export function MetadataOnlyLayout({
  children,
}: Readonly<{ children: ReactNode }>): ReactNode {
  return children;
}

import Link from "next/link";
import { getRequestLocale } from "@/i18n/request-locale";
import { getTranslations } from "next-intl/server";
import { LanguageSwitcher } from "@/components/language-switcher";
import { HomeSectionLink } from "@/components/layout/home-section-link";
import { PublicMenu } from "@/components/layout/public-menu";
import { NeonLogoMark } from "@/components/atoms/neon-logo-mark";
import { BG_DEEP, TEXT } from "@/constants/neon";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";
import { SkipLink } from "@/components/atoms/skip-link";
import { MAIN_CONTENT_ID } from "@/constants/a11y";
import { HOME_SECTION } from "@/constants/home-sections";
import { cn } from "@/lib/utils";

const PUBLIC_HEADER_MAX_WIDTH_PX = 1200;
const PUBLIC_HEADER_BRAND = "Pedro Marins";

const PUBLIC_HEADER_NAV_ITEMS = [
  { section: HOME_SECTION.SERVICES, labelKey: "nav.services" },
  { section: HOME_SECTION.WORK, labelKey: "nav.work" },
  { href: PUBLIC_ROUTE_PATHS.PARTNERS, labelKey: "nav.partners" },
  { href: PUBLIC_ROUTE_PATHS.CAROUSELS, labelKey: "nav.carousels" },
  { href: PUBLIC_ROUTE_PATHS.BLOG, labelKey: "nav.blog" },
  { section: HOME_SECTION.ABOUT, labelKey: "nav.about" },
] as const;

interface PublicNavLinksProps {
  t: (key: string) => string;
  className: string;
  linkClassName: string;
}

function PublicNavLinks({
  t,
  className,
  linkClassName,
}: Readonly<PublicNavLinksProps>): React.ReactElement {
  const linkClass = cn(
    "font-medium text-text-muted no-underline transition-colors hover:text-text-primary",
    linkClassName,
  );
  return (
    <nav className={className}>
      {PUBLIC_HEADER_NAV_ITEMS.map((item) =>
        "section" in item ? (
          <HomeSectionLink
            key={item.labelKey}
            section={item.section}
            className={linkClass}
          >
            {t(item.labelKey)}
          </HomeSectionLink>
        ) : (
          <Link key={item.labelKey} href={item.href} className={linkClass}>
            {t(item.labelKey)}
          </Link>
        ),
      )}
    </nav>
  );
}

/**
 * Home link with the monogram (decorative) and the brand name. The name is
 * visually hidden on small screens but always in the link text, so the
 * accessible name matches what sighted users read.
 */
export function PublicHeaderBrand(): React.ReactElement {
  return (
    <Link
      href={PUBLIC_ROUTE_PATHS.HOME}
      className="flex shrink-0 items-center gap-3"
      style={{
        fontSize: "20px",
        fontWeight: 800,
        color: TEXT,
        textDecoration: "none",
        letterSpacing: "-0.02em",
      }}
    >
      <NeonLogoMark
        boxShadow="0 0 12px rgba(0,212,255,0.15), inset 0 0 12px rgba(0,212,255,0.15)"
        decorative
      />
      <span className="sr-only sm:not-sr-only">{PUBLIC_HEADER_BRAND}</span>
    </Link>
  );
}

interface PublicHeaderBarProps {
  /** A translator of the `common` messages. */
  t: (key: string) => string;
  locale: string;
}

/** The menu, the languages and a booking button that stays on small screens. */
export function PublicHeaderBar({
  t,
  locale,
}: Readonly<PublicHeaderBarProps>): React.ReactElement {
  return (
    <header
      className="sticky top-0 z-[100]"
      style={{
        padding: "12px 0",
        background: "rgba(6, 10, 18, 0.85)",
        backdropFilter: "blur(20px)",
        WebkitBackdropFilter: "blur(20px)",
        borderBottom: "1px solid rgba(0, 212, 255, 0.08)",
      }}
    >
      <div
        className="mx-auto flex min-w-0 items-center justify-between gap-3 px-4 sm:px-6"
        style={{ maxWidth: `${PUBLIC_HEADER_MAX_WIDTH_PX}px` }}
      >
        <PublicHeaderBrand />
        <div className="flex items-center gap-2 sm:gap-3 lg:gap-6">
          <PublicNavLinks
            t={t}
            className="hidden items-center gap-6 lg:flex"
            linkClassName="py-1 text-sm"
          />
          <div className="hidden lg:block">
            <LanguageSwitcher currentLocale={locale} variant="neon" />
          </div>
          <Link
            href={PUBLIC_ROUTE_PATHS.BOOK}
            className="landing-cta-primary whitespace-nowrap px-3 py-2.5 text-sm sm:px-4"
          >
            {t("nav.bookCall")}
          </Link>
          <PublicMenu
            openLabel={t("nav.openMenu")}
            closeLabel={t("nav.closeMenu")}
          >
            <PublicNavLinks
              t={t}
              className="flex flex-col"
              linkClassName="border-b border-neon-card-border py-3.5 text-base"
            />
            <div className="pt-4">
              <LanguageSwitcher currentLocale={locale} variant="neon" />
            </div>
          </PublicMenu>
        </div>
      </div>
    </header>
  );
}

export async function PublicHeader(): Promise<React.ReactElement> {
  const t = await getTranslations("common");
  return <PublicHeaderBar t={t} locale={await getRequestLocale()} />;
}

/** Full-page wrapper for marketing/blog routes (header + scrollable main). */
export function PublicShellFrame({
  children,
}: Readonly<{
  children: React.ReactNode;
}>): Promise<React.ReactElement> {
  return Promise.resolve(
    <div
      className="flex min-h-screen flex-col"
      style={{ background: BG_DEEP, position: "relative", zIndex: 1 }}
    >
      <SkipLink />
      <PublicHeader />
      <main id={MAIN_CONTENT_ID} tabIndex={-1} className="flex-1">
        {children}
      </main>
    </div>,
  );
}

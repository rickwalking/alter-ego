import Link from "next/link";
import type { MarketingFooterProps } from "@/app/(public)/(marketing)/types";
import { HomeSectionLink } from "@/components/layout/home-section-link";
import { HOME_SECTION } from "@/constants/home-sections";
import {
  PRIVACY_POLICY_PATHS,
  PUBLIC_ROUTE_PATHS,
} from "@/constants/public-routes";
import { SOCIAL_PROFILES } from "@/constants/social";

const LINK_CLASS =
  "inline-block py-1 text-text-muted no-underline underline-offset-4 hover:text-text-primary hover:underline";

/**
 * The site's pages, the privacy policy in the language of the page, the social
 * profiles and the copyright.
 */
export function MarketingFooter({
  t,
  locale,
}: Readonly<MarketingFooterProps>): React.ReactElement {
  const pages = [
    ["partners", PUBLIC_ROUTE_PATHS.PARTNERS],
    ["blog", PUBLIC_ROUTE_PATHS.BLOG],
    ["carousels", PUBLIC_ROUTE_PATHS.CAROUSELS],
    ["privacy", PRIVACY_POLICY_PATHS[locale]],
  ] as const;
  return (
    <footer className="relative z-[1] mt-10 border-t border-[rgba(0,212,255,0.06)] bg-[rgba(6,10,18,0.5)] py-10">
      <div className="mx-auto flex max-w-[1200px] flex-wrap items-center justify-between gap-x-10 gap-y-6 px-6 text-sm">
        <ul className="flex list-none flex-wrap gap-x-6 gap-y-2 p-0">
          <li>
            <HomeSectionLink
              section={HOME_SECTION.SERVICES}
              className={LINK_CLASS}
            >
              {t("footer.services")}
            </HomeSectionLink>
          </li>
          {pages.map(([page, href]) => (
            <li key={page}>
              <Link href={href} className={LINK_CLASS}>
                {t(`footer.${page}`)}
              </Link>
            </li>
          ))}
          {SOCIAL_PROFILES.map(({ name, href }) => (
            <li key={name}>
              <a
                href={href}
                target="_blank"
                rel="noopener noreferrer"
                className={LINK_CLASS}
              >
                {name}
              </a>
            </li>
          ))}
        </ul>
        <p className="font-mono text-xs text-text-dim">© 2026 Pedro Marins</p>
      </div>
    </footer>
  );
}

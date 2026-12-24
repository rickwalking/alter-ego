import Link from "next/link";
import { MarketingWorkflow } from "@/app/(public)/(marketing)/marketing-workflow";
import type { MarketingSectionTextProps } from "@/app/(public)/(marketing)/types";
import { NeonBadge } from "@/components/atoms/neon-badge";
import { HomeSectionLink } from "@/components/layout/home-section-link";
import { HOME_SECTION } from "@/constants/home-sections";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";

function CtaIcon({ path }: Readonly<{ path: string }>): React.ReactElement {
  return (
    <svg
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={path} />
    </svg>
  );
}

function HeroHeading({
  t,
}: Readonly<MarketingSectionTextProps>): React.ReactElement {
  return (
    <h1
      className="text-[clamp(40px,6vw,72px)] font-black leading-[1.05] tracking-[-0.03em] mb-5 text-text-primary break-words"
      data-testid="hero-heading"
    >
      <span className="sr-only">{t("hero.titleLine1")}</span>
      <span
        aria-hidden="true"
        className="hero-glitch"
        data-text={t("hero.titleLine1")}
      >
        {t("hero.titleLine1")}
      </span>
      <br />
      <span className="bg-gradient-to-br from-neon-cyan to-neon-magenta bg-clip-text text-transparent">
        {t("hero.titleHighlight")}
      </span>
    </h1>
  );
}

function HeroActions({
  t,
}: Readonly<MarketingSectionTextProps>): React.ReactElement {
  return (
    <div className="landing-cta-row">
      <div className="landing-cta-pair" data-testid="hero-actions">
        <Link
          href={PUBLIC_ROUTE_PATHS.BOOK}
          className="landing-cta-primary"
          data-testid="cta-primary"
        >
          <CtaIcon path="M3 5h18v16H3zM16 3v4M8 3v4M3 11h18" />
          {t("bookCall")}
        </Link>
        <HomeSectionLink
          section={HOME_SECTION.SERVICES}
          className="landing-cta-ghost"
        >
          <CtaIcon path="M12 5v14M5 12l7 7 7-7" />
          {t("hero.services")}
        </HomeSectionLink>
      </div>
    </div>
  );
}

/** What I do, the way to book, and an illustrative workflow after them. */
export function MarketingHero({
  t,
}: Readonly<MarketingSectionTextProps>): React.ReactElement {
  return (
    <section className="relative z-[1] min-h-[85vh] flex overflow-x-clip items-center py-[60px] max-[900px]:min-h-0 max-[600px]:py-10">
      <div className="max-w-[1200px] w-full mx-auto px-6 grid grid-cols-[1.2fr_1fr] gap-[60px] items-center max-[900px]:grid-cols-1 max-[900px]:gap-10">
        <div className="min-w-0">
          <NeonBadge className="mb-5">{t("hero.badge")}</NeonBadge>
          <HeroHeading t={t} />
          <p className="mb-9 max-w-[480px] text-lg leading-[1.7] text-text-muted">
            {t("hero.subtitle")}
          </p>
          <HeroActions t={t} />
        </div>
        <MarketingWorkflow t={t} />
      </div>
    </section>
  );
}

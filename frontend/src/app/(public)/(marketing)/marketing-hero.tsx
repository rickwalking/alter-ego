import Link from "next/link";
import { TEXT_MUTED } from "@/constants/neon";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";
import { MarketingHeroTerminal } from "@/app/(public)/(marketing)/marketing-hero-terminal";
import type { MarketingHeroProps } from "@/app/(public)/(marketing)/types";

function CtaIcon({ children }: Readonly<{ children: React.ReactNode }>) {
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
    >
      {children}
    </svg>
  );
}

export function MarketingHero({
  t,
}: Readonly<MarketingHeroProps>): React.ReactElement {
  return (
    <section className="relative z-[1] min-h-[85vh] flex overflow-x-clip items-center py-[60px] max-[600px]:min-h-0 max-[600px]:py-10">
      <div className="max-w-[1200px] w-full mx-auto px-6 grid grid-cols-[1.2fr_1fr] gap-[60px] items-center max-[900px]:grid-cols-1 max-[900px]:gap-10">
        <div className="min-w-0">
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
          <p
            style={{
              fontSize: "18px",
              color: TEXT_MUTED,
              maxWidth: "480px",
              lineHeight: 1.7,
              marginBottom: "36px",
            }}
          >
            {t("hero.subtitle")}
          </p>
          <div className="landing-cta-row">
            <div className="landing-cta-pair" data-testid="hero-actions">
              <Link
                href={PUBLIC_ROUTE_PATHS.BOOK}
                className="landing-cta-primary"
                data-testid="cta-primary"
              >
                <CtaIcon>
                  <path d="M3 5h18v16H3zM16 3v4M8 3v4M3 11h18" />
                </CtaIcon>
                {t("hero.bookCall")}
              </Link>
              <Link
                href={PUBLIC_ROUTE_PATHS.CHAT}
                className="landing-cta-ghost"
              >
                <CtaIcon>
                  <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
                </CtaIcon>
                {t("hero.chat")}
              </Link>
            </div>
          </div>
        </div>

        <MarketingHeroTerminal t={t} />
      </div>
    </section>
  );
}

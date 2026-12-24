import Image from "next/image";
import { MarketingSection } from "@/app/(public)/(marketing)/marketing-section";
import type { MarketingSectionTextProps } from "@/app/(public)/(marketing)/types";
import { HOME_SECTION } from "@/constants/home-sections";
import { SOCIAL_PROFILES } from "@/constants/social";

function SocialLinks(): React.ReactElement {
  return (
    <ul className="mt-6 flex list-none flex-wrap gap-3 p-0">
      {SOCIAL_PROFILES.map(({ name, href }) => (
        <li key={name}>
          <a
            href={href}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 rounded-md border border-[rgba(0,212,255,0.15)] bg-[rgba(0,212,255,0.08)] px-4 py-2 text-[13px] font-semibold text-neon-cyan no-underline transition-colors hover:border-neon-cyan hover:bg-neon-cyan-dim"
          >
            <svg
              width="14"
              height="14"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />
              <polyline points="15 3 21 3 21 9" />
              <line x1="10" y1="14" x2="21" y2="3" />
            </svg>
            {name}
          </a>
        </li>
      ))}
    </ul>
  );
}

/** Who the visitor will work with. */
export function MarketingAbout({
  t,
}: Readonly<MarketingSectionTextProps>): React.ReactElement {
  return (
    <MarketingSection id={HOME_SECTION.ABOUT} title={t("about.title")}>
      <div className="grid min-w-0 grid-cols-1 items-center gap-8 min-[900px]:grid-cols-[320px_1fr] min-[900px]:gap-14">
        <Image
          src="/about-pedro.jpg"
          alt="Pedro Marins"
          width={360}
          height={480}
          className="aspect-[3/4] w-full max-w-[320px] rounded-xl border border-[rgba(0,212,255,0.1)] object-cover"
          unoptimized
        />
        <div className="min-w-0 max-w-[65ch] space-y-4 leading-relaxed text-text-muted">
          <p className="text-lg text-text-primary">{t("about.intro")}</p>
          <p>{t("about.career")}</p>
          <p>{t("about.direct")}</p>
          <SocialLinks />
        </div>
      </div>
    </MarketingSection>
  );
}

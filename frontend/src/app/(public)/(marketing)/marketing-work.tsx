import Link from "next/link";
import { MarketingSection } from "@/app/(public)/(marketing)/marketing-section";
import type { MarketingSectionTextProps } from "@/app/(public)/(marketing)/types";
import { HOME_SECTION } from "@/constants/home-sections";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";
import { SOCIAL_LINKS } from "@/constants/social";

const PROJECTS = [
  { id: "benchmark", repository: `${SOCIAL_LINKS.GITHUB}/llm-benchmark` },
  {
    id: "reels",
    repository: `${SOCIAL_LINKS.GITHUB}/telegram-reels-pipeline`,
  },
  { id: "carona", repository: `${SOCIAL_LINKS.GITHUB}/carona-solidaria` },
] as const;

type Project = (typeof PROJECTS)[number];

function ProjectCard({
  project: { id, repository },
  t,
}: Readonly<
  MarketingSectionTextProps & { project: Project }
>): React.ReactElement {
  const nameId = `project-${id}`;
  const linkId = `${nameId}-repository`;
  return (
    <li className="flex min-w-0 flex-col rounded-lg border border-neon-card-border bg-bg-card p-6">
      <h3 id={nameId} className="font-bold text-text-primary">
        {t(`work.items.${id}.name`)}
      </h3>
      <p className="mb-5 mt-2 text-sm leading-relaxed text-text-muted">
        {t(`work.items.${id}.text`)}
      </p>
      <a
        id={linkId}
        href={repository}
        target="_blank"
        rel="noopener noreferrer"
        aria-labelledby={`${linkId} ${nameId}`}
        className="mt-auto self-start py-1 text-sm font-semibold text-neon-cyan underline-offset-4 hover:underline"
      >
        {t("work.repository")}
      </a>
    </li>
  );
}

/** My own projects: Alter-Ego first, then the public repositories. */
export function MarketingWork({
  t,
}: Readonly<MarketingSectionTextProps>): React.ReactElement {
  return (
    <MarketingSection id={HOME_SECTION.WORK} title={t("work.title")}>
      <div className="flex min-w-0 flex-col items-start gap-6 rounded-lg border border-[rgba(0,212,255,0.15)] bg-gradient-to-br from-[rgba(0,212,255,0.08)] to-[rgba(255,39,112,0.04)] p-6 sm:p-8 min-[900px]:flex-row min-[900px]:items-center min-[900px]:justify-between min-[900px]:gap-12">
        <div className="min-w-0">
          <h3 className="text-2xl font-extrabold tracking-tight text-text-primary">
            {t("work.items.alterEgo.name")}
          </h3>
          <p className="mt-3 max-w-[65ch] leading-relaxed text-text-muted">
            {t("work.items.alterEgo.text")}
          </p>
        </div>
        <Link
          href={PUBLIC_ROUTE_PATHS.CHAT}
          className="landing-cta-ghost shrink-0 whitespace-nowrap"
        >
          {t("work.tryAlterEgo")}
        </Link>
      </div>
      <ul className="mt-6 grid list-none grid-cols-1 gap-6 p-0 min-[900px]:grid-cols-3">
        {PROJECTS.map((project) => (
          <ProjectCard key={project.id} project={project} t={t} />
        ))}
      </ul>
    </MarketingSection>
  );
}

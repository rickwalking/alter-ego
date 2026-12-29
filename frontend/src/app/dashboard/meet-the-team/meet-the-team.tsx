"use client";

import { useTranslations } from "next-intl";
import {
  CREATE_STEP_IDS,
  CREATE_STEP_ORDER,
  type CreateStepId,
} from "@/app/dashboard/create/step-ids";
import { LoadProblem } from "@/components/molecules/load-problem";
import { NeonTopBar } from "@/components/organisms/neon-top-bar";
import { DASHBOARD_PAGE_FONT_FAMILY } from "@/constants/dashboard-page";
import { usePublicationAllowed } from "@/modules/business-profile";
import { useStudioTeam } from "@/modules/studio-team";
import { AgentIntro, YourTurn } from "./agent-intro";
import { AutopilotExample } from "./autopilot-example";
import { Ending } from "./ending";
import {
  BriefExample,
  OutlineExample,
  ReviewExample,
  SourcesExample,
} from "./examples";
import { SlidesExample } from "./slides-example";
import { StepName } from "./step-name";

/** Says that the names are on their way, or that they did not come. */
function TeamNews(): React.ReactElement | null {
  const loading = useTranslations("studioLoading");
  const team = useStudioTeam();
  if (team.isError) {
    return (
      <LoadProblem
        what="team"
        className="mt-6"
        retrying={team.isFetching}
        onRetry={() => team.refetch()}
      />
    );
  }
  return (
    <p role="status" className="sr-only">
      {team.isPending ? loading("team") : null}
    </p>
  );
}

function BriefWords(): React.ReactElement {
  const brief = useTranslations("meetTheTeam.brief");
  return <YourTurn>{brief("text")}</YourTurn>;
}

function ReviewWords(): React.ReactElement {
  const publishes = usePublicationAllowed();
  return <AgentIntro role="review" you={publishes ? "you" : "youFiles"} />;
}

/** Who speaks at each step, and what they hand over. */
const STEP_CONTENT: Readonly<
  Record<CreateStepId, { words: React.ReactNode; example: React.ReactNode }>
> = {
  [CREATE_STEP_IDS.BRIEF]: {
    words: <BriefWords />,
    example: <BriefExample />,
  },
  [CREATE_STEP_IDS.RESEARCH]: {
    words: <AgentIntro role="research" />,
    example: <SourcesExample />,
  },
  [CREATE_STEP_IDS.OUTLINE]: {
    words: <AgentIntro role="story" />,
    example: <OutlineExample />,
  },
  [CREATE_STEP_IDS.SLIDES]: {
    words: (
      <div className="space-y-10">
        <AgentIntro role="writing" />
        <AgentIntro role="design" />
      </div>
    ),
    example: <SlidesExample />,
  },
  [CREATE_STEP_IDS.REVIEW]: {
    words: <ReviewWords />,
    example: <ReviewExample />,
  },
};

/** One step on the line that joins them all. */
function Step({
  stepId,
  number,
}: Readonly<{ stepId: CreateStepId; number: number }>): React.ReactElement {
  const { words, example } = STEP_CONTENT[stepId];
  return (
    <li className="group relative pb-14 pl-11 last:pb-0 md:pl-16">
      <span
        aria-hidden="true"
        className="absolute top-10 bottom-0 left-[15px] w-px bg-[color:var(--color-neon-card-border)] group-last:hidden"
      />
      <span
        aria-hidden="true"
        className="absolute top-0 left-0 flex h-8 w-8 items-center justify-center rounded-full border border-neon-cyan! text-sm font-semibold tabular-nums text-neon-cyan"
      >
        {number}
      </span>
      <h2 className="mb-5 text-lg font-bold leading-8 text-text-primary">
        <StepName stepId={stepId} />
      </h2>
      <div className="grid items-start gap-8 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)] lg:gap-14">
        {words}
        {example}
      </div>
    </li>
  );
}

/** The agent who may run the others, told last. */
function Autopilot(): React.ReactElement {
  const t = useTranslations("meetTheTeam");
  return (
    <section className="rounded-lg border border-[color:var(--color-neon-card-border)] bg-bg-card p-5 md:p-8">
      <h2 className="mb-6 text-2xl font-bold text-text-primary">
        {t("autopilotTitle")}
      </h2>
      <AgentIntro role="autopilot" />
      <div className="mt-8">
        <AutopilotExample />
      </div>
    </section>
  );
}

/** Introduces the studio's agents to a beginner, in the order of the work. */
export function MeetTheTeam(): React.ReactElement {
  const t = useTranslations("meetTheTeam");
  return (
    <div
      className="relative flex-1 text-text-primary"
      style={{ fontFamily: DASHBOARD_PAGE_FONT_FAMILY }}
    >
      <NeonTopBar title={t("title")} />
      <div className="mx-auto max-w-[1120px] space-y-16 px-4 py-8 md:px-8 md:py-12">
        <div>
          <p className="max-w-[34ch] text-2xl font-bold leading-8 text-text-primary md:text-[28px] md:leading-9">
            {t("lead")}
          </p>
          <p className="mt-4 max-w-[62ch] text-[15px] leading-6 text-text-muted">
            {t("how")}
          </p>
          <TeamNews />
        </div>
        <ol className="list-none p-0">
          {CREATE_STEP_ORDER.map((stepId, at) => (
            <Step key={stepId} stepId={stepId} number={at + 1} />
          ))}
        </ol>
        <Autopilot />
        <Ending />
      </div>
    </div>
  );
}

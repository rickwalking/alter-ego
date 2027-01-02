"use client";

import { useTranslations } from "next-intl";
import { EDITORIAL_PHASES } from "@/constants/editorial-workflow";
import type { EditorialWorkflowState, RoundAnswer } from "@/modules/editorial";
import { AgentLine } from "./agent-line";

const ROLE_OF_PHASE = {
  [EDITORIAL_PHASES.RESEARCH]: "research",
  [EDITORIAL_PHASES.OUTLINE]: "story",
  [EDITORIAL_PHASES.CONTENT]: "writing",
  [EDITORIAL_PHASES.IMAGES]: "design",
} as const;

export interface RoundAnswerLineProps {
  state: EditorialWorkflowState;
  phase: keyof typeof ROLE_OF_PHASE;
  /** Without a box, for a place that has its own frame. */
  plain?: boolean;
}

/** Says what was counted: slides, and sources. */
function useFacts(): (answer: RoundAnswer) => string[] {
  const t = useTranslations("create.roundAnswer");
  return (answer) => {
    const { slides, stayed = [], unknown = [], added, removed } = answer;
    return [
      slides.length > 0 &&
        t("slides", { count: slides.length, list: slides.join(", ") }),
      stayed.length > 0 &&
        t("stayed", { count: stayed.length, list: stayed.join(", ") }),
      unknown.length > 0 &&
        t("unknown", { count: unknown.length, list: unknown.join(", ") }),
      added > 0 && t("added", { count: added }),
      removed > 0 && t("removed", { count: removed }),
    ].filter((fact) => fact !== false);
  };
}

/** What the agent of a step did with the newest feedback, in their own words. */
export function RoundAnswerLine({
  state,
  phase,
  plain,
}: Readonly<RoundAnswerLineProps>): React.JSX.Element | null {
  const t = useTranslations("create.roundAnswer");
  const factsOf = useFacts();
  const answer = state.round_answers?.[phase];
  if (!answer) {
    return null;
  }
  return (
    <AgentLine
      role={ROLE_OF_PHASE[phase]}
      line={answer.said || t(`${phase}.${answer.outcome}`)}
      facts={factsOf(answer)}
      plain={plain}
      testId="round-answer"
    />
  );
}

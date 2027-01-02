"use client";

import { useTranslations } from "next-intl";
import { EDITORIAL_PHASES } from "@/constants/editorial-workflow";
import type { EditorialWorkflowState } from "@/modules/editorial";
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

/** What the agent of a step did with the newest feedback, in their own words. */
export function RoundAnswerLine({
  state,
  phase,
  plain,
}: Readonly<RoundAnswerLineProps>): React.JSX.Element | null {
  const t = useTranslations("create.roundAnswer");
  const answer = state.round_answers?.[phase];
  if (!answer) {
    return null;
  }
  const { slides, stayed = [], added, removed } = answer;
  const facts = [
    slides.length > 0 &&
      t("slides", { count: slides.length, list: slides.join(", ") }),
    stayed.length > 0 &&
      t("stayed", { count: stayed.length, list: stayed.join(", ") }),
    added > 0 && t("added", { count: added }),
    removed > 0 && t("removed", { count: removed }),
  ].filter((fact) => fact !== false);
  return (
    <AgentLine
      role={ROLE_OF_PHASE[phase]}
      line={answer.said || t(`${phase}.${answer.outcome}`)}
      facts={facts}
      plain={plain}
      testId="round-answer"
    />
  );
}

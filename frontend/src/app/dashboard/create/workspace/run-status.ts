/**
 * Who works on a carousel now, and what they say about it.
 *
 * A line says only what the run told. When it told nothing, it says who has the
 * carousel; when that is not known either, it says so.
 */
import { SLIDE_GENERATION_STATUS } from "@/constants/create";
import { EDITORIAL_REVIEW_ACTIONS } from "@/constants/blog-ai";
import {
  EDITORIAL_PHASES,
  RUN_WORK_ACTS,
} from "@/constants/editorial-workflow";
import type { EditorialWorkflowState } from "@/modules/publishing";
import type { StudioRole } from "@/modules/studio-team";
import { nextEditorialPhase } from "./editorial-phase-labels";
import { livePictures } from "./live-pictures";

type Work = NonNullable<EditorialWorkflowState["run_work"]>;

/** A text of `editorialWorkflow.runProgress`; `slides` are named in its words. */
export interface RunText {
  key: string;
  values?: Record<string, string | number>;
  slides?: number[];
}

export interface RunStatus {
  role: StudioRole;
  line: RunText;
  fact: RunText | null;
}

const PHASE_ROLES: Readonly<Record<string, StudioRole>> = {
  [EDITORIAL_PHASES.RESEARCH]: "research",
  [EDITORIAL_PHASES.OUTLINE]: "story",
  [EDITORIAL_PHASES.CONTENT]: "writing",
  [EDITORIAL_PHASES.DESIGN]: "design",
  [EDITORIAL_PHASES.IMAGES]: "design",
  [EDITORIAL_PHASES.FINAL_REVIEW]: "review",
};

/** The step the run makes: the server says it, or the decision taken on this page. */
export function phaseBeingMade(
  state: EditorialWorkflowState,
  runningAction: string | null | undefined,
): string | null {
  if (state.run_phase) {
    return state.run_phase;
  }
  if (runningAction === EDITORIAL_REVIEW_ACTIONS.APPROVE) {
    return nextEditorialPhase(state.current_phase);
  }
  if (runningAction === EDITORIAL_REVIEW_ACTIONS.REVISE) {
    return state.current_phase;
  }
  const isFirstStep =
    state.current_phase === EDITORIAL_PHASES.RESEARCH &&
    state.research_findings.length === 0;
  return isFirstStep ? EDITORIAL_PHASES.RESEARCH : null;
}

function counted(key: string, { done, total }: Work): RunText | null {
  return typeof done === "number" && total
    ? { key: `facts.${key}`, values: { done, total } }
    : null;
}

function line(key: string, values?: RunText["values"]): RunText {
  return { key: `lines.${key}`, ...(values && { values }) };
}

function searchLine({ done, dropped }: Work): RunText {
  return typeof done === "number"
    ? line("found", { kept: done, dropped: dropped ?? 0 })
    : line("searching");
}

function slidesLine(key: string, { slides = [] }: Work): RunText {
  return { ...line(key, { count: slides.length }), slides };
}

const WORK_STATUS: Readonly<Record<string, (work: Work) => RunStatus>> = {
  [RUN_WORK_ACTS.READING]: ({ site }) => ({
    role: "research",
    line: site ? line("reading", { site }) : line("readingPage"),
    fact: null,
  }),
  [RUN_WORK_ACTS.SEARCHING]: (work) => ({
    role: "research",
    line: searchLine(work),
    fact: null,
  }),
  [RUN_WORK_ACTS.SUMMING_UP]: (work) => ({
    role: "research",
    line: work.site
      ? line("summingUp", { site: work.site })
      : line("summingUpSource"),
    fact: counted("sources", work),
  }),
  [RUN_WORK_ACTS.PLANNING]: () => ({
    role: "story",
    line: line("planning"),
    fact: null,
  }),
  [RUN_WORK_ACTS.WRITING]: (work) => ({
    role: "writing",
    line: line("writing"),
    fact: counted("written", work),
  }),
  [RUN_WORK_ACTS.VOICE]: (work) => ({
    role: "writing",
    line: line("voice"),
    fact: counted("reread", work),
  }),
  [RUN_WORK_ACTS.REWRITING]: (work) => ({
    role: "writing",
    line: slidesLine("rewriting", work),
    fact: null,
  }),
  [RUN_WORK_ACTS.TELLING_APART]: (work) => ({
    role: "writing",
    line: slidesLine("tellingApart", work),
    fact: null,
  }),
  [RUN_WORK_ACTS.CHECKING]: () => ({
    role: "review",
    line: line("checking"),
    fact: null,
  }),
  [RUN_WORK_ACTS.TRANSLATING]: () => ({
    role: "writing",
    line: line("translating"),
    fact: null,
  }),
  [RUN_WORK_ACTS.POSTS]: () => ({
    role: "writing",
    line: line("posts"),
    fact: null,
  }),
};

/** What the designer says while pictures are drawn; null when none is. */
function pictureStatus(state: EditorialWorkflowState): RunStatus | null {
  const pictures = livePictures(state);
  const slidesThatAre = (status: string): number[] =>
    pictures.filter((one) => one.status === status).map((one) => one.number);
  const drawing = slidesThatAre(SLIDE_GENERATION_STATUS.IN_FLIGHT);
  if (drawing.length === 0) {
    return null;
  }
  const failed = slidesThatAre(SLIDE_GENERATION_STATUS.FAILED);
  const slides = failed.length > 0 ? failed : drawing;
  return {
    role: "design",
    line: {
      ...line(failed.length > 0 ? "pictureFailed" : "drawing", {
        count: slides.length,
      }),
      slides,
    },
    fact: {
      key: "facts.pictures",
      values: {
        done: slidesThatAre(SLIDE_GENERATION_STATUS.DONE).length,
        total: pictures.length,
      },
    },
  };
}

function phaseStatus(phase: string | null): RunStatus {
  const role = PHASE_ROLES[phase ?? ""];
  return phase && role
    ? { role, line: line(`phase.${phase}`), fact: null }
    : { role: "autopilot", line: line("unknown"), fact: null };
}

/**
 * Who works now and what they say. The last step passes over the pictures that are
 * ready, and nobody draws them again.
 */
export function runStatus(
  state: EditorialWorkflowState,
  phase: string | null,
): RunStatus {
  if (typeof state.waiting_ahead === "number") {
    return {
      role: phaseStatus(phase).role,
      line: { key: "waitingAhead", values: { count: state.waiting_ahead } },
      fact: { key: "waitingHint" },
    };
  }
  const told = state.run_work && WORK_STATUS[state.run_work.act];
  if (told && state.run_work) {
    return told(state.run_work);
  }
  const pictures =
    phase === EDITORIAL_PHASES.FINAL_REVIEW ? null : pictureStatus(state);
  return pictures ?? phaseStatus(phase);
}

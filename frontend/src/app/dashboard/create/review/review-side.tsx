"use client";

import { usePersonalDeployment } from "@/components/providers";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import { CreateRunProgressBanner } from "@/app/dashboard/create/workspace/create-run-progress-banner";
import { WorkflowErrorAlert } from "@/app/dashboard/create/workspace/create-workflow-panel-parts";
import type { CreateWorkflowApi } from "@/app/dashboard/create/workspace/create-workflow-panel-state";
import { FilesNotice } from "./files-notice";
import { useCarouselCheck } from "./final-review";
import { isApproved } from "./readiness";
import { ReviewChannels } from "./review-channels";
import { ReviewDecisions } from "./review-decisions";
import { ReviewFindings } from "./review-findings";
import { ReviewScores } from "./review-scores";
import type { ReviewPageData } from "./use-review-page";

interface ReviewSideProps {
  page: ReviewPageData;
  onSeeSlide: (number: number) => void;
  /** What to do about a run that failed. */
  failedCard: React.ReactNode;
}

/** Who works on the carousel now. */
function Working({
  workflow,
}: Readonly<{ workflow: CreateWorkflowApi }>): React.JSX.Element | null {
  const { state, refreshState } = workflow;
  if (state?.phase_status !== WORKFLOW_PHASE_STATUS.IN_PROGRESS) {
    return null;
  }
  return (
    <CreateRunProgressBanner
      state={state}
      runningAction={workflow.runningAction}
      onCheckAgain={() => void refreshState()}
      checkAgainDisabled={workflow.loading}
      plain
    />
  );
}

/** Files of the slides, even if a change came after them. */
function hasFiles({ waitingFiles }: ReviewPageData): boolean {
  return waitingFiles === null || waitingFiles === "owed";
}

/** What stands in for files that are not there. */
function Files({
  page,
}: Readonly<Pick<ReviewSideProps, "page">>): React.JSX.Element | null {
  if (page.waitingFiles === null) {
    return null;
  }
  return (
    <FilesNotice
      files={page.waitingFiles}
      projectId={page.project.id}
      onRebuilt={page.onRebuilt}
      onStale={() => void page.refreshAll()}
    />
  );
}

/** What the reviewer found, or that the check is still to come. */
function Findings({
  page,
  onSeeSlide,
}: Readonly<Pick<ReviewSideProps, "page" | "onSeeSlide">>): React.JSX.Element {
  const { state, refreshState } = page.workflow;
  return (
    <ReviewFindings
      points={page.points}
      check={useCarouselCheck(state, refreshState)}
      onSeeSlide={onSeeSlide}
      onCheckAgain={() => void refreshState()}
    />
  );
}

/** What the page asks for now: a decision, a channel, or patience. */
function SideBody({
  page,
  onSeeSlide,
  failedCard,
}: Readonly<ReviewSideProps>): React.JSX.Element {
  const { workflow, points, texts } = page;
  const { state } = workflow;
  const personal = usePersonalDeployment();
  if (!state || isApproved(state)) {
    return (
      <>
        <Files page={page} />
        {hasFiles(page) ? <ReviewChannels page={page} /> : null}
      </>
    );
  }
  if (state.phase_status === WORKFLOW_PHASE_STATUS.FAILED) {
    return <>{failedCard}</>;
  }
  const scoresHold =
    !personal && points.some((point) => point.holds && point.kind !== "check");
  return (
    <>
      <Findings page={page} onSeeSlide={onSeeSlide} />
      <ReviewScores state={state} />
      <Files page={page} />
      {workflow.awaitingHumanReview ? (
        <ReviewDecisions
          state={state}
          workflow={workflow}
          textsWait={texts.waiting}
          filesWait={page.waitingFiles !== null}
          scoresHold={scoresHold}
        />
      ) : null}
    </>
  );
}

/** Beside the slides: what was found and the decision, or where it goes now. */
export function ReviewSide(
  props: Readonly<ReviewSideProps>,
): React.JSX.Element {
  const { workflow } = props.page;
  return (
    <div className="min-w-0 space-y-6">
      <Working workflow={workflow} />
      <WorkflowErrorAlert error={workflow.error} />
      <SideBody {...props} />
    </div>
  );
}

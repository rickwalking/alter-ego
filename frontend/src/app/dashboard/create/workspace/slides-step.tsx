"use client";

import { useCallback, useMemo } from "react";
import { useTranslations } from "next-intl";
import { SLIDE_GENERATION_STATUS } from "@/constants/create";
import {
  EDITORIAL_PHASES,
  EDITORIAL_WORKFLOW_TRANSPORT_MODE,
} from "@/constants/editorial-workflow";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import { SlideEditorPage } from "@/modules/slide-editor";
import { AgentLine } from "./agent-line";
import { CreateRunProgressBanner } from "./create-run-progress-banner";
import type { CreateWorkflowApi } from "./create-workflow-panel-state";
import { livePictures, pictureNumbers } from "./live-pictures";
import { RoundAnswerLine } from "./round-answer-line";
import { WorkflowLiveUpdatesDisconnected } from "./workflow-live-updates-disconnected";

interface SlidesStepProps {
  projectId: string;
  workflow: CreateWorkflowApi;
  /** The class of a font the drawings use and the page has to load. */
  fontClassName: string;
}

/** Who works on the slides now, or the designer once every picture is there. */
function WhoWorks({
  workflow,
}: Readonly<Pick<SlidesStepProps, "workflow">>): React.JSX.Element | null {
  const t = useTranslations("create.slidesStep");
  const { state, refreshState, loading, runningAction } = workflow;
  if (state?.phase_status === WORKFLOW_PHASE_STATUS.IN_PROGRESS) {
    return (
      <CreateRunProgressBanner
        state={state}
        runningAction={runningAction}
        onCheckAgain={() => void refreshState()}
        checkAgainDisabled={loading}
        plain
      />
    );
  }
  if (state?.phase_status !== WORKFLOW_PHASE_STATUS.AWAITING_HUMAN) {
    return null;
  }
  if (state.current_phase === EDITORIAL_PHASES.CONTENT) {
    return (
      <RoundAnswerLine state={state} phase={EDITORIAL_PHASES.CONTENT} plain />
    );
  }
  if (state.current_phase !== EDITORIAL_PHASES.IMAGES) {
    return null;
  }
  if (state.round_answers?.[EDITORIAL_PHASES.IMAGES]) {
    return (
      <RoundAnswerLine state={state} phase={EDITORIAL_PHASES.IMAGES} plain />
    );
  }
  const count = pictureNumbers(state).length;
  return <AgentLine role="design" line={t("picturesReady", { count })} plain />;
}

/** Changes whenever the carousel goes on or a run begins or ends. */
function turnOf(state: CreateWorkflowApi["state"]): string {
  return [state?.current_phase, state?.phase_status, state?.lock_version].join(
    ":",
  );
}

/** The slides as they look, with who works on them above. */
export function SlidesStep({
  projectId,
  workflow,
  fontClassName,
}: Readonly<SlidesStepProps>): React.JSX.Element {
  const { state, refreshState } = workflow;
  const drawing = useMemo(
    () =>
      livePictures(state)
        .filter(({ status }) => status === SLIDE_GENERATION_STATUS.IN_FLIGHT)
        .map(({ number }) => number),
    [state],
  );
  const onMoved = useCallback(() => void refreshState(), [refreshState]);
  return (
    <div className="space-y-4">
      {workflow.transportMode ===
      EDITORIAL_WORKFLOW_TRANSPORT_MODE.DISCONNECTED ? (
        <WorkflowLiveUpdatesDisconnected
          onRetry={workflow.reconnectLiveUpdates}
        />
      ) : null}
      <div className="overflow-hidden rounded-lg border border-[color:var(--color-neon-cyan-border-30)] lg:h-[calc(100dvh-150px)] lg:min-h-160">
        <SlideEditorPage
          projectId={projectId}
          fontClassName={fontClassName}
          step={{
            status: <WhoWorks workflow={workflow} />,
            drawing,
            turn: turnOf(state),
            onDecided: onMoved,
          }}
        />
      </div>
    </div>
  );
}

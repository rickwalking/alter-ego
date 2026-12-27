"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonTextarea } from "@/components/atoms/neon-textarea";
import { BG_CARD } from "@/constants/neon";
import { EDITORIAL_PHASES } from "@/constants/editorial-workflow";
import {
  AutoRepairButton,
  ImagePromptReview,
  type WorkflowFeedback,
} from "@/modules/editorial";
import type { EditorialWorkflowState } from "@/modules/publishing";
import {
  useWorkflowFeedback,
  type CreateWorkflowApi,
} from "./create-workflow-panel-state";
import { WorkflowErrorAlert } from "./create-workflow-panel-parts";
import { pictureNumbers } from "./live-pictures";
import { PicturesToDraw } from "./pictures-to-draw";

const FIELD_ID = "slides-feedback";

interface WorkflowProps {
  workflow: CreateWorkflowApi;
}

interface SlidesStepToolsProps extends WorkflowProps {
  projectId: string;
  /** Whether the carousel is at this step now, and not past it. */
  live: boolean;
}

function picturesAreMade(state: EditorialWorkflowState | null): boolean {
  return state?.current_phase === EDITORIAL_PHASES.IMAGES;
}

interface AnotherVersionProps {
  workflow: CreateWorkflowApi;
  what: "texts" | "pictures";
  form: WorkflowFeedback;
  /** What is missing before it can be sent, besides the words. */
  missing?: string | null;
  onSend: () => void;
  children?: React.ReactNode;
}

/** Say what should be different, and send it. */
function AnotherVersion({
  workflow,
  what,
  form,
  missing = null,
  onSend,
  children,
}: Readonly<AnotherVersionProps>): React.JSX.Element {
  const t = useTranslations("create.slidesStep.again");
  const problem = missing ?? form.feedbackError;
  return (
    <form
      className="space-y-3"
      onSubmit={(event) => {
        event.preventDefault();
        onSend();
      }}
    >
      <div className="space-y-1">
        <label className="block font-semibold" htmlFor={FIELD_ID}>
          {t(`${what}.label`)}
        </label>
        <p id={`${FIELD_ID}-hint`} className="text-text-muted">
          {t(`${what}.hint`)}
        </p>
      </div>
      {children}
      <NeonTextarea
        id={FIELD_ID}
        aria-describedby={`${FIELD_ID}-hint`}
        value={form.feedback}
        rows={3}
        onChange={(event) => {
          form.setFeedback(event.target.value);
          form.setFeedbackError(null);
        }}
      />
      {problem ? (
        <p role="alert" className="text-destructive">
          {problem}
        </p>
      ) : null}
      <NeonButton
        type="submit"
        variant="outline"
        disabled={workflow.loading || !workflow.awaitingHumanReview}
      >
        {t(`${what}.send`)}
      </NeonButton>
    </form>
  );
}

/** Ask for all texts to be written again. */
function OtherTexts({ workflow }: Readonly<WorkflowProps>): React.JSX.Element {
  const form = useWorkflowFeedback(workflow.state, workflow.revise);
  return (
    <AnotherVersion
      workflow={workflow}
      what="texts"
      form={form}
      onSend={form.handleRevise}
    />
  );
}

/** Ask for other pictures on the slides that get a tick. */
function OtherPictures({
  workflow,
}: Readonly<WorkflowProps>): React.JSX.Element {
  const { state, revise } = workflow;
  const t = useTranslations("create.slidesStep.again.pictures");
  const [picked, setPicked] = useState<number[]>([]);
  const [asked, setAsked] = useState(false);
  const form = useWorkflowFeedback(state, async (feedback) => {
    const next = await revise(feedback, { pictureSlides: picked });
    setPicked([]);
    setAsked(false);
    return next;
  });
  const nonePicked = picked.length === 0;
  return (
    <AnotherVersion
      workflow={workflow}
      what="pictures"
      form={form}
      missing={asked && nonePicked ? t("pickOne") : null}
      onSend={() => {
        setAsked(true);
        if (!nonePicked) {
          form.handleRevise();
        }
      }}
    >
      <PicturesToDraw
        numbers={pictureNumbers(state)}
        picked={picked}
        onPick={setPicked}
      />
    </AnotherVersion>
  );
}

/** Below the editor: ask for other texts or pictures. */
export function SlidesStepTools({
  workflow,
  projectId,
  live,
}: Readonly<SlidesStepToolsProps>): React.JSX.Element {
  const { state, awaitingHumanReview, refreshState } = workflow;
  const atPictures = picturesAreMade(state);
  const Again = atPictures ? OtherPictures : OtherTexts;
  const asks = live && !(atPictures && pictureNumbers(state).length === 0);
  return (
    <div className="space-y-4 text-sm">
      <WorkflowErrorAlert error={workflow.error} />
      {asks ? (
        <div className="rounded-lg p-5" style={{ background: BG_CARD }}>
          <Again workflow={workflow} />
        </div>
      ) : null}
      {live && awaitingHumanReview && !atPictures ? (
        <AutoRepairButton
          projectId={projectId}
          onRepaired={() => void refreshState()}
        />
      ) : null}
      <ImagePromptReview prompts={state?.slide_image_prompts} readOnly />
    </div>
  );
}

"use client";

import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonTextarea } from "@/components/atoms/neon-textarea";
import { usePressed } from "@/lib/use-pressed";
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
import { LayoutLine, OtherPicture } from "./other-picture";

const FIELD_ID = "slides-feedback";
const SEND = "send";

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
  form: WorkflowFeedback;
  hint: string;
  onSend: () => void;
}

/** Say what should be different, and send it. */
function AnotherVersion({
  workflow,
  form,
  hint,
  onSend,
}: Readonly<AnotherVersionProps>): React.JSX.Element {
  const t = useTranslations("create.slidesStep.again.texts");
  const { pressed, press } = usePressed(workflow.loading);
  const problem = form.feedbackError;
  return (
    <form
      className="space-y-3"
      onSubmit={(event) => {
        event.preventDefault();
        if (form.feedback.trim()) {
          press(SEND);
        }
        onSend();
      }}
    >
      <div className="space-y-1">
        <label className="block font-semibold" htmlFor={FIELD_ID}>
          {t("label")}
        </label>
        <p id={`${FIELD_ID}-hint`} className="text-text-muted">
          {hint}
        </p>
      </div>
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
        loading={pressed === SEND}
        disabled={workflow.loading || !workflow.awaitingHumanReview}
      >
        {t("send")}
      </NeonButton>
    </form>
  );
}

/** Ask for a change to the texts; the pictures there are stay. */
function OtherTexts({ workflow }: Readonly<WorkflowProps>): React.JSX.Element {
  const t = useTranslations("create.slidesStep.again.texts");
  const form = useWorkflowFeedback(workflow.state, workflow.revise);
  const hints = [
    t("hint"),
    picturesAreMade(workflow.state) && t("withPictures"),
  ];
  return (
    <AnotherVersion
      workflow={workflow}
      form={form}
      hint={hints.filter(Boolean).join(" ")}
      onSend={form.handleRevise}
    />
  );
}

/** Below the editor: ask for other texts, or read where another picture comes from. */
export function SlidesStepTools({
  workflow,
  projectId,
  live,
}: Readonly<SlidesStepToolsProps>): React.JSX.Element {
  const { state, awaitingHumanReview, refreshState } = workflow;
  const atPictures = picturesAreMade(state);
  const hasPictures = atPictures && pictureNumbers(state).length > 0;
  return (
    <div className="space-y-4 text-sm">
      <WorkflowErrorAlert error={workflow.error} />
      {live ? (
        <div className="rounded-lg p-5" style={{ background: BG_CARD }}>
          <OtherTexts workflow={workflow} />
        </div>
      ) : null}
      {live && hasPictures ? <OtherPicture /> : null}
      {live ? <LayoutLine /> : null}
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

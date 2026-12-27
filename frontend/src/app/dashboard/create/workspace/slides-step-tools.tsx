"use client";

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
import { useAgentName } from "@/modules/studio-team";
import {
  useWorkflowFeedback,
  type CreateWorkflowApi,
} from "./create-workflow-panel-state";
import { WorkflowErrorAlert } from "./create-workflow-panel-parts";
import { pictureNumbers } from "./live-pictures";

const FIELD_ID = "slides-feedback";
const DESIGNER = "design";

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
  onSend: () => void;
}

/** Say what should be different, and send it. */
function AnotherVersion({
  workflow,
  form,
  onSend,
}: Readonly<AnotherVersionProps>): React.JSX.Element {
  const t = useTranslations("create.slidesStep.again.texts");
  const problem = form.feedbackError;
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
          {t("label")}
        </label>
        <p id={`${FIELD_ID}-hint`} className="text-text-muted">
          {t("hint")}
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
        disabled={workflow.loading || !workflow.awaitingHumanReview}
      >
        {t("send")}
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
      form={form}
      onSend={form.handleRevise}
    />
  );
}

/** Another picture is asked for in the editor. */
function OtherPicture(): React.JSX.Element {
  const t = useTranslations("create.slidesStep");
  const agentName = useAgentName();
  return (
    <p className="text-text-muted">
      {t("otherPicture", { name: agentName(DESIGNER) ?? t("designer") })}
    </p>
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
      {live && !atPictures ? (
        <div className="rounded-lg p-5" style={{ background: BG_CARD }}>
          <OtherTexts workflow={workflow} />
        </div>
      ) : null}
      {live && hasPictures ? <OtherPicture /> : null}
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

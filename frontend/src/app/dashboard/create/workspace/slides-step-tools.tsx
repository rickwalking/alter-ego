"use client";

import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonTextarea } from "@/components/atoms/neon-textarea";
import { BG_CARD } from "@/constants/neon";
import { EDITORIAL_PHASES } from "@/constants/editorial-workflow";
import { AutoRepairButton, ImagePromptReview } from "@/modules/editorial";
import type { EditorialWorkflowState } from "@/modules/publishing";
import {
  useWorkflowFeedback,
  type CreateWorkflowApi,
} from "./create-workflow-panel-state";
import { WorkflowErrorAlert } from "./create-workflow-panel-parts";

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

/** Ask for all texts, or all pictures, to be made again. */
function AnotherVersion({
  workflow,
}: Readonly<WorkflowProps>): React.JSX.Element {
  const { state, loading, awaitingHumanReview } = workflow;
  const t = useTranslations("create.slidesStep");
  const form = useWorkflowFeedback(state, workflow.revise);
  const what = picturesAreMade(state) ? "pictures" : "texts";
  return (
    <form
      className="space-y-3"
      onSubmit={(event) => {
        event.preventDefault();
        form.handleRevise();
      }}
    >
      <div className="space-y-1">
        <label className="block font-semibold" htmlFor={FIELD_ID}>
          {t(`again.${what}.label`)}
        </label>
        <p id={`${FIELD_ID}-hint`} className="text-text-muted">
          {t(`again.${what}.hint`)}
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
      {form.feedbackError ? (
        <p role="alert" className="text-destructive">
          {form.feedbackError}
        </p>
      ) : null}
      <NeonButton
        type="submit"
        variant="outline"
        disabled={loading || !awaitingHumanReview}
      >
        {t(`again.${what}.send`)}
      </NeonButton>
    </form>
  );
}

/** Below the editor: what changes all slides at once. */
export function SlidesStepTools({
  workflow,
  projectId,
  live,
}: Readonly<SlidesStepToolsProps>): React.JSX.Element {
  const { state, awaitingHumanReview, refreshState } = workflow;
  return (
    <div className="space-y-4 text-sm">
      <WorkflowErrorAlert error={workflow.error} />
      {live ? (
        <div className="rounded-lg p-5" style={{ background: BG_CARD }}>
          <AnotherVersion workflow={workflow} />
        </div>
      ) : null}
      {live && awaitingHumanReview && !picturesAreMade(state) ? (
        <AutoRepairButton
          projectId={projectId}
          onRepaired={() => void refreshState()}
        />
      ) : null}
      <ImagePromptReview prompts={state?.slide_image_prompts} readOnly />
    </div>
  );
}

import { renderWithProviders as render, screen } from "@/test/utils";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import {
  CREATE_STEP_IDS,
  type CreateStepId,
} from "@/app/dashboard/create/step-ids";
import {
  EDITORIAL_PHASES,
  EDITORIAL_WORKFLOW_TRANSPORT_MODE,
} from "@/constants/editorial-workflow";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import type { EditorialWorkflowState } from "@/modules/publishing";
import type { useEditorialWorkflow } from "@/modules/editorial";
import { CreateWorkflowPanel } from "./create-workflow-panel";

vi.mock("@/modules/slide-editor", () => ({
  WaitingEditsNotice: ({ step }: { step: string }) => (
    <p>edits wait at {step}</p>
  ),
}));

const waitingState: EditorialWorkflowState = {
  project_id: "project-1",
  current_phase: EDITORIAL_PHASES.FINAL_REVIEW,
  phase_status: WORKFLOW_PHASE_STATUS.AWAITING_HUMAN,
  research_findings: [],
  outline: [],
  slide_drafts: [],
  status: "draft",
};

function buildWorkflow(
  state: EditorialWorkflowState,
  overrides?: Partial<ReturnType<typeof useEditorialWorkflow>>,
): ReturnType<typeof useEditorialWorkflow> {
  return {
    state,
    phaseEvents: [],
    loading: false,
    error: null,
    transportMode: EDITORIAL_WORKFLOW_TRANSPORT_MODE.SSE,
    reconnectLiveUpdates: vi.fn(),
    start: vi.fn(() => Promise.resolve(state)),
    resume: vi.fn(() => Promise.resolve(state)),
    refreshState: vi.fn(() => Promise.resolve(state)),
    approve: vi.fn(() => Promise.resolve(state)),
    revise: vi.fn(() => Promise.resolve(state)),
    awaitingHumanReview:
      state.phase_status === WORKFLOW_PHASE_STATUS.AWAITING_HUMAN,
    hasActiveWorkflow: true,
    settling: false,
    runningAction: null,
    ...overrides,
  };
}

function renderPanel(
  state: EditorialWorkflowState,
  viewStepId: CreateStepId = CREATE_STEP_IDS.REVIEW,
  workflowStepId: CreateStepId = CREATE_STEP_IDS.REVIEW,
): void {
  render(
    <CreateWorkflowPanel
      projectId={state.project_id}
      topic="AI security"
      audience="Security leaders"
      brief="Review AI security risks"
      workflow={buildWorkflow(state)}
      viewStepId={viewStepId}
      workflowStepId={workflowStepId}
    />,
  );
}

/** Gherkin: tests/features/page-bugs-ae0713.feature */
describe("CreateWorkflowPanel changes in the slide editor", () => {
  // Scenario: Approving while changes wait in the slide editor
  it.each([
    [EDITORIAL_PHASES.FINAL_REVIEW, CREATE_STEP_IDS.REVIEW, true],
    [EDITORIAL_PHASES.OUTLINE, CREATE_STEP_IDS.OUTLINE, false],
  ])("looks for them at %s: %s %s", (phase, step, looks) => {
    renderPanel(
      { ...waitingState, current_phase: phase, lock_version: 4 },
      step,
      step,
    );
    const notice = screen.queryByText(`edits wait at ${phase}:4`);
    expect(notice !== null).toBe(looks);
  });
});

function gateState(
  overrides: Partial<EditorialWorkflowState>,
): EditorialWorkflowState {
  return {
    project_id: "project-1",
    current_phase: EDITORIAL_PHASES.RESEARCH,
    phase_status: WORKFLOW_PHASE_STATUS.AWAITING_HUMAN,
    research_findings: [],
    outline: [],
    slide_drafts: [],
    status: "draft",
    ...overrides,
  };
}

/** Scenarios: tests/features/create-flow-ui-ae0415.feature. */
describe("CreateWorkflowPanel live gates (AE-0415)", () => {
  // Scenario: The live research gate shows the findings and their sources
  it("lists the research findings with their sources on the live research gate", () => {
    renderPanel(
      gateState({
        research_findings: [
          { source: "https://example.com/a", key_points: ["Point A"] },
          { source: "https://example.com/b", key_points: ["Point B"] },
        ],
      }),
      CREATE_STEP_IDS.RESEARCH,
      CREATE_STEP_IDS.RESEARCH,
    );

    expect(screen.getByText("https://example.com/a")).toBeInTheDocument();
    expect(screen.getByText("Point B")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Approve Phase" })).toBeEnabled();
  });

  // Scenario: The live outline gate shows the slide titles and key points
  it("lists the outline titles and key points on the live outline gate", () => {
    renderPanel(
      gateState({
        current_phase: EDITORIAL_PHASES.OUTLINE,
        outline: [
          { title: "Hook slide", key_points: ["Why now"] },
          { title: "Closing slide", key_points: [] },
        ],
      }),
      CREATE_STEP_IDS.OUTLINE,
      CREATE_STEP_IDS.OUTLINE,
    );

    expect(screen.getByText("Hook slide")).toBeInTheDocument();
    expect(screen.getByText("Why now")).toBeInTheDocument();
    expect(screen.getByText("Closing slide")).toBeInTheDocument();
  });

  // Scenario: Keep prompt review scoped to the slides step
  it("does not show what the pictures were asked for on another step", () => {
    renderPanel(
      gateState({
        current_phase: EDITORIAL_PHASES.IMAGES,
        slide_image_prompts: [
          { slide_index: 1, title: "Hook", image_prompt: "a lamp on a desk" },
        ],
      }),
      CREATE_STEP_IDS.OUTLINE,
      CREATE_STEP_IDS.SLIDES,
    );

    expect(screen.queryByDisplayValue("a lamp on a desk")).toBeNull();
  });

  // Scenario: A reload during a running phase keeps the running state
  it("shows the running banner and no review actions while a run executes", () => {
    renderPanel(
      gateState({
        current_phase: EDITORIAL_PHASES.CONTENT,
        phase_status: WORKFLOW_PHASE_STATUS.IN_PROGRESS,
      }),
      CREATE_STEP_IDS.SLIDES,
      CREATE_STEP_IDS.SLIDES,
    );

    expect(screen.getByTestId("run-progress-banner")).toBeInTheDocument();
    expect(screen.queryByLabelText("Feedback")).not.toBeInTheDocument();
    expect(screen.queryByTestId("auto-repair")).not.toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Approve Phase" }),
    ).toBeDisabled();
  });
});

/** Scenarios: tests/features/workflow-stream-recovery-ae0440.feature. */
describe("CreateWorkflowPanel live updates (AE-0440)", () => {
  function renderWithTransport(
    workflow: ReturnType<typeof useEditorialWorkflow>,
    viewStepId: CreateStepId = CREATE_STEP_IDS.REVIEW,
  ): void {
    render(
      <CreateWorkflowPanel
        projectId={waitingState.project_id}
        topic="AI security"
        audience="Security leaders"
        brief="Review AI security risks"
        workflow={workflow}
        viewStepId={viewStepId}
        workflowStepId={CREATE_STEP_IDS.REVIEW}
      />,
    );
  }

  // Scenario: Live updates disconnect after the reconnect budget is spent
  // Scenario: Retry reconnects a disconnected stream
  it("shows the disconnected state and retries on click", async () => {
    const reconnectLiveUpdates = vi.fn();
    renderWithTransport(
      buildWorkflow(waitingState, {
        transportMode: EDITORIAL_WORKFLOW_TRANSPORT_MODE.DISCONNECTED,
        reconnectLiveUpdates,
      }),
    );

    expect(screen.getByText("Live updates disconnected")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(reconnectLiveUpdates).toHaveBeenCalledTimes(1);
  });

  it("shows the disconnected state on a past step too", () => {
    renderWithTransport(
      buildWorkflow(waitingState, {
        transportMode: EDITORIAL_WORKFLOW_TRANSPORT_MODE.DISCONNECTED,
      }),
      CREATE_STEP_IDS.SLIDES,
    );

    expect(screen.getByTestId("live-updates-disconnected")).toBeInTheDocument();
  });

  it("hides the disconnected state while the stream is live", () => {
    renderWithTransport(buildWorkflow(waitingState));

    expect(
      screen.queryByTestId("live-updates-disconnected"),
    ).not.toBeInTheDocument();
  });
});

/** Gherkin: tests/features/feedback-rounds-ae0745.feature */
describe("CreateWorkflowPanel taking a source out", () => {
  const research = gateState({ research_findings: [{ source: "Page" }] });
  const panel = (workflow: ReturnType<typeof useEditorialWorkflow>) => (
    <CreateWorkflowPanel
      projectId="project-1"
      topic="AI"
      audience="Leaders"
      brief=""
      workflow={workflow}
      viewStepId={CREATE_STEP_IDS.RESEARCH}
      workflowStepId={CREATE_STEP_IDS.RESEARCH}
    />
  );

  // Scenario: A source is taken out on the page
  it("sends its place without any feedback", async () => {
    const workflow = buildWorkflow(research);
    render(panel(workflow));
    await userEvent.click(screen.getByRole("button", { name: /source/i }));
    expect(workflow.revise).toHaveBeenCalledWith("", { removedSources: [1] });
  });

  // Scenario: The pasted text is sent
  it("sends the text of an unread link", async () => {
    const workflow = buildWorkflow(
      gateState({ research_findings: [{ source: "Page", unread: true }] }),
    );
    render(panel(workflow));
    await userEvent.type(screen.getByLabelText(/text of page/i), "Text");
    await userEvent.click(
      screen.getByRole("button", { name: /use this text/i }),
    );
    expect(workflow.revise).toHaveBeenCalledWith("", {
      pastedTexts: [{ position: 1, text: "Text" }],
    });
  });

  // Scenario: Nothing can be taken out while a run is going
  it("offers nothing while a decision is being sent", () => {
    render(panel(buildWorkflow(research, { loading: true })));
    expect(screen.queryByRole("button", { name: /source/i })).toBeNull();
  });
});

/**
 * The create workspace page, behaviour pinned before the page was split into
 * a workspace hook and parts. Covers the loading / not-found states, the step
 * routing, starting and retrying the workflow and the publish-step hand-off.
 */
import type { ReactNode } from "react";
import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/api-client";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import { EDITORIAL_PHASES } from "@/constants/editorial-workflow";
import { CREATE_STEP_IDS } from "@/app/dashboard/create/step-ids";
import type { EditorialWorkflowState } from "@/modules/publishing";
import CreateWorkspacePage from "./page";

const nav = vi.hoisted(() => ({
  push: vi.fn(),
  replace: vi.fn(),
  step: null as string | null,
}));
const hooks = vi.hoisted(() => ({
  project: vi.fn<() => unknown>(),
  workflow: vi.fn<() => unknown>(),
  workflowOptions: vi.fn(),
  reprocess: vi.fn<() => unknown>(),
  retry: vi.fn<() => unknown>(),
  retryOptions: vi.fn<(options: unknown) => void>(),
  follow: vi.fn<(options: unknown) => unknown>(),
}));

vi.mock("next/navigation", () => ({
  useParams: () => ({ id: "p1" }),
  useRouter: () => ({ push: nav.push, replace: nav.replace }),
  useSearchParams: () => ({ get: () => nav.step }),
}));
vi.mock("next-intl", () => ({
  useTranslations: () => (key: string) => key,
}));
vi.mock("@/components/atoms/neon-spinner", () => ({
  NeonSpinner: () => <div>spinner</div>,
}));
vi.mock("@/components/organisms/neon-top-bar", () => ({
  NeonTopBar: ({
    title,
    breadcrumb,
  }: {
    title: string;
    breadcrumb?: readonly { label: string; href?: string }[];
  }) => (
    <div>
      <h1>{title}</h1>
      <span>crumbs:{breadcrumb?.map((item) => item.label).join("|")}</span>
    </div>
  ),
}));
vi.mock("@/modules/editorial", () => ({
  useCarouselProject: () => hooks.project(),
  useGenerationLog: () => ({}),
  useEditorialWorkflow: (_id: string, options: unknown) => {
    hooks.workflowOptions(options);
    return hooks.workflow();
  },
  WorkflowFailedCard: ({
    onRetry,
    recoveryAction,
    restartLabel,
    restartDisabled,
    checkingRecovery,
  }: {
    onRetry: () => void;
    recoveryAction?: ReactNode;
    restartLabel?: string;
    restartDisabled?: boolean;
    checkingRecovery?: boolean;
  }) => (
    <div data-testid="failed-card" data-checking={checkingRecovery}>
      {recoveryAction}
      <button
        type="button"
        aria-label={restartLabel}
        onClick={onRetry}
        disabled={restartDisabled}
      >
        retry-card
      </button>
    </div>
  ),
  useCarouselReprocess: () => hooks.reprocess(),
  CarouselReprocess: () => <div>reprocess-control</div>,
  useCarouselRetry: (options: unknown) => {
    hooks.retryOptions(options);
    return hooks.retry();
  },
  CarouselRetryAction: ({ onRetry }: { onRetry: () => void }) => (
    <button type="button" onClick={onRetry}>
      retry-control
    </button>
  ),
}));
vi.mock("@/app/dashboard/create/use-follow-workflow-step", () => ({
  useFollowWorkflowStep: (options: unknown) => hooks.follow(options),
}));
vi.mock("@/app/dashboard/create/create-progress-steps", () => ({
  CreateProgressSteps: ({
    activeStepId,
    onStepChange,
    completedStepIds,
  }: {
    activeStepId: string;
    onStepChange: (id: string) => void;
    completedStepIds?: string[];
  }) => (
    <div>
      <span>progress:{activeStepId}</span>
      <span>completed:{completedStepIds?.join(",") ?? "none"}</span>
      <button type="button" onClick={() => onStepChange("review")}>
        step-review
      </button>
      <button type="button" onClick={() => onStepChange("outline")}>
        step-outline
      </button>
    </div>
  ),
}));
vi.mock("@/app/dashboard/create/create-workspace-sidebar", () => ({
  CreateWorkspaceSidebar: () => <aside>sidebar</aside>,
}));
vi.mock("@/app/dashboard/create/workspace/brief-step-content", () => ({
  BriefStepContent: ({
    workflowStarted,
    onStartWorkflow,
    onSourcesChange,
    sourceCount,
  }: {
    workflowStarted: boolean;
    onStartWorkflow: (withMaterials: boolean) => Promise<void>;
    onSourcesChange: (sources: unknown[]) => void;
    sourceCount: number;
  }) => (
    <div>
      <span>brief started:{String(workflowStarted)}</span>
      <span>sources:{sourceCount}</span>
      <button
        type="button"
        onClick={() =>
          onSourcesChange([
            { title: "S", content: "C", source_type: "note", id: "x" },
          ])
        }
      >
        add-source
      </button>
      <button type="button" onClick={() => void onStartWorkflow(true)}>
        start-with
      </button>
      <button type="button" onClick={() => void onStartWorkflow(false)}>
        start-without
      </button>
    </div>
  ),
}));
vi.mock("@/app/dashboard/create/workspace/workflow-step-content", () => ({
  WorkflowStepContent: ({ activeStepId }: { activeStepId: string }) => (
    <div>workflow-step:{activeStepId}</div>
  ),
}));

vi.mock("@/app/dashboard/create/workspace/slides-step", () => ({
  SlidesStep: () => <div>slides-editor</div>,
}));
vi.mock("@/app/dashboard/create/workspace/slides-step-tools", () => ({
  SlidesStepTools: ({ live }: { live: boolean }) => (
    <div>tools live:{String(live)}</div>
  ),
}));
vi.mock("@/app/dashboard/create/review/review-page", () => ({
  ReviewPage: ({ failedCard }: { failedCard: ReactNode }) => (
    <div data-testid="review-page">{failedCard}</div>
  ),
}));
vi.mock("@/modules/studio-team", () => ({
  StudioTeamCard: () => <div>team</div>,
}));
vi.mock("@/app/dashboard/create/workspace/create-generation-log", () => ({
  CreateGenerationLog: () => <div>log</div>,
}));
vi.mock("./drawing-font", () => ({ drawingFont: { className: "font" } }));

const project = {
  id: "p1",
  topic: "AI",
  audience: "devs",
  niche: "brief text",
  current_phase: "brief",
};

function workflowState(
  overrides: Partial<EditorialWorkflowState> = {},
): EditorialWorkflowState {
  return {
    project_id: "p1",
    current_phase: EDITORIAL_PHASES.CONTENT,
    phase_status: WORKFLOW_PHASE_STATUS.AWAITING_HUMAN,
    research_findings: [],
    outline: [],
    slide_drafts: [],
    status: "draft",
    ...overrides,
  };
}

function setWorkflow(
  state: EditorialWorkflowState | null,
  start = vi.fn(() =>
    Promise.resolve(workflowState({ current_phase: "research" })),
  ),
) {
  hooks.workflow.mockReturnValue({
    state,
    hasActiveWorkflow: state !== null,
    start,
  });
  return start;
}

interface ReprocessMock {
  stuckKind?: string | null;
  pending?: boolean;
  error?: string | null;
  progressVisible?: boolean;
  checking?: boolean;
}

function setReprocess(overrides: ReprocessMock = {}): void {
  const {
    stuckKind = null,
    pending = false,
    error = null,
    progressVisible = false,
    checking = false,
  } = overrides;
  hooks.reprocess.mockReturnValue({
    capability: { stuck_kind: stuckKind },
    pending,
    canSubmit: false,
    error,
    progressVisible,
    failedAgain: false,
    checking,
    reprocess: vi.fn(),
  });
}

interface RetryMock {
  visible?: boolean;
  pending?: boolean;
  toast?: { id: number; message: string; variant: "success" | "error" } | null;
}

const retryAction = vi.fn<() => Promise<void>>();
const dismissToast = vi.fn<() => void>();

function setRetry(overrides: RetryMock = {}): void {
  const { visible = false, pending = false, toast = null } = overrides;
  hooks.retry.mockReturnValue({
    capability: null,
    pending,
    canSubmit: visible,
    error: null,
    visible,
    checking: false,
    toast,
    dismissToast,
    retry: retryAction,
  });
}

beforeEach(() => {
  vi.clearAllMocks();
  nav.step = null;
  setRetry();
  hooks.project.mockReturnValue({
    data: project,
    isLoading: false,
    isError: false,
  });
  setWorkflow(null);
  setReprocess();
});

describe("CreateWorkspacePage", () => {
  // Scenario: The first load shows the shape of the content
  it("shows the shape of the workspace while the project loads", () => {
    hooks.project.mockReturnValue({ isLoading: true, isError: false });
    render(<CreateWorkspacePage />);
    expect(screen.getByTestId("loading-workspace")).toBeInTheDocument();
  });

  /** Gherkin: review-without-files-ae0751.feature */
  // Scenario: The first step does not flash
  it("shows a loading sign until the step is known", () => {
    hooks.workflow.mockReturnValue({ state: null, settling: true });
    render(<CreateWorkspacePage />);
    expect(screen.getByTestId("loading-workspace")).toBeInTheDocument();
    expect(screen.queryByText("start-with")).toBeNull();
  });

  // Scenario: The first step does not flash
  it("shows no brief while it moves to the present step", () => {
    setWorkflow(workflowState());
    render(<CreateWorkspacePage />);
    expect(screen.getByTestId("loading-workspace")).toBeInTheDocument();
    expect(screen.queryByText("start-with")).toBeNull();
  });

  // Scenario: Only a missing carousel is called missing
  it("says that the project does not exist after a 404", () => {
    hooks.project.mockReturnValue({ error: new ApiError(404, "gone") });
    render(<CreateWorkspacePage />);
    expect(screen.getByText("errors.projectNotFound")).toBeInTheDocument();
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });

  // Scenario: Only a missing carousel is called missing
  it.each([new ApiError(500, "down"), new Error("offline")])(
    "offers to try again after %s",
    (error) => {
      const refetch = vi.fn();
      hooks.project.mockReturnValue({ error, refetch });
      render(<CreateWorkspacePage />);
      expect(screen.getByRole("alert")).toHaveTextContent("workspace");
      expect(screen.queryByText("errors.projectNotFound")).toBeNull();
      fireEvent.click(screen.getByRole("button", { name: "retry" }));
      expect(refetch).toHaveBeenCalledOnce();
    },
  );

  // Scenario: A failed refresh keeps the content
  it("keeps the workspace when reading it again fails", () => {
    hooks.project.mockReturnValue({
      data: project,
      error: new ApiError(500, "down"),
    });
    render(<CreateWorkspacePage />);
    expect(screen.queryByText("workspace")).toBeNull();
    expect(screen.queryByText("errors.projectNotFound")).toBeNull();
  });

  it("does not fetch workflow state for a project that never started", () => {
    render(<CreateWorkspacePage />);
    expect(hooks.workflowOptions).toHaveBeenCalledWith({ initialFetch: false });
  });

  /** Scenario: Workspace breadcrumb uses the same display title */
  it("shows the title in the workspace breadcrumb when one is set", () => {
    hooks.project.mockReturnValue({
      data: { ...project, title: "AI Guide" },
      isLoading: false,
      isError: false,
    });
    render(<CreateWorkspacePage />);
    expect(
      screen.getByText("crumbs:topBar.projects|AI Guide"),
    ).toBeInTheDocument();
  });

  /** Scenario: Workspace breadcrumb falls back to the topic */
  it("falls back to the topic in the workspace breadcrumb", () => {
    render(<CreateWorkspacePage />);
    expect(screen.getByText("crumbs:topBar.projects|AI")).toBeInTheDocument();
  });

  it("fetches workflow state once the project has a phase", () => {
    hooks.project.mockReturnValue({
      data: { ...project, current_phase: "content" },
      isLoading: false,
      isError: false,
    });
    render(<CreateWorkspacePage />);
    expect(hooks.workflowOptions).toHaveBeenCalledWith({ initialFetch: true });
  });

  it("starts with the materials and opens the step the workflow is on", async () => {
    const start = setWorkflow(null);
    render(<CreateWorkspacePage />);
    expect(screen.getByText("progress:brief")).toBeInTheDocument();
    expect(screen.getByText("completed:none")).toBeInTheDocument();
    fireEvent.click(screen.getByText("add-source"));
    expect(screen.getByText("sources:1")).toBeInTheDocument();
    fireEvent.click(screen.getByText("start-with"));
    expect(screen.getByText("brief started:true")).toBeInTheDocument();
    await waitFor(() =>
      expect(nav.push).toHaveBeenCalledWith(
        "/dashboard/create/p1?step=research",
      ),
    );
    expect(start).toHaveBeenCalledWith({
      topic: "AI",
      audience: "devs",
      brief: "brief text",
      sources: [{ title: "S", content: "C", source_type: "note" }],
    });
  });

  it("starts without materials when asked", async () => {
    const start = setWorkflow(null);
    render(<CreateWorkspacePage />);
    fireEvent.click(screen.getByText("add-source"));
    fireEvent.click(screen.getByText("start-without"));
    await waitFor(() => expect(start).toHaveBeenCalled());
    expect(start).toHaveBeenCalledWith(
      expect.objectContaining({ sources: [] }),
    );
  });

  it("re-enables the start when it fails", async () => {
    setWorkflow(
      null,
      vi.fn(() => Promise.reject(new Error("boom"))),
    );
    render(<CreateWorkspacePage />);
    fireEvent.click(screen.getByText("start-with"));
    await waitFor(() =>
      expect(screen.getByText("brief started:false")).toBeInTheDocument(),
    );
    expect(nav.push).not.toHaveBeenCalled();
  });

  it("moves an active workflow off the brief step", () => {
    setWorkflow(workflowState());
    render(<CreateWorkspacePage />);
    expect(screen.getByText("progress:slides")).toBeInTheDocument();
    expect(
      screen.getByText("completed:brief,research,outline"),
    ).toBeInTheDocument();
    expect(nav.replace).toHaveBeenCalledWith(
      "/dashboard/create/p1?step=slides",
    );
    expect(hooks.follow).toHaveBeenCalledWith(
      expect.objectContaining({
        activeStepId: "brief",
        workflowStepId: "slides",
        hasActiveWorkflow: true,
      }),
    );
  });

  it("follows the workflow with a replace", () => {
    setWorkflow(workflowState());
    nav.step = "slides";
    render(<CreateWorkspacePage />);
    expect(nav.replace).not.toHaveBeenCalled();
    const { onFollow } = hooks.follow.mock.calls[0]?.[0] as {
      onFollow: (id: string) => void;
    };
    onFollow("review");
    expect(nav.replace).toHaveBeenCalledWith(
      "/dashboard/create/p1?step=review",
    );
  });

  it("routes step changes", () => {
    setWorkflow(workflowState());
    nav.step = "slides";
    render(<CreateWorkspacePage />);
    expect(screen.getByText("slides-editor")).toBeInTheDocument();
    fireEvent.click(screen.getByText("step-review"));
    expect(nav.push).toHaveBeenCalledWith("/dashboard/create/p1?step=review");
    fireEvent.click(screen.getByText("step-outline"));
    expect(nav.push).toHaveBeenCalledWith("/dashboard/create/p1?step=outline");
  });

  /** Gherkin: slides-step-ae0742.feature */
  // Scenario: The first texts are being written
  it("keeps the ordinary step while the first texts are written", () => {
    const writing = { phase_status: WORKFLOW_PHASE_STATUS.IN_PROGRESS };
    setWorkflow(workflowState(writing));
    nav.step = "slides";
    const { rerender } = render(<CreateWorkspacePage />);
    expect(screen.getByText("workflow-step:slides")).toBeInTheDocument();
    expect(screen.queryByText("slides-editor")).not.toBeInTheDocument();

    setWorkflow(workflowState());
    rerender(<CreateWorkspacePage />);
    expect(screen.getByText("slides-editor")).toBeInTheDocument();
    expect(screen.getByText("tools live:true")).toBeInTheDocument();
    expect(screen.getByText("sidebar")).toBeInTheDocument();
  });

  // Scenario: The slides stay open to look at after the step
  it("opens the editor from a later step without its tools", () => {
    setWorkflow(
      workflowState({ current_phase: EDITORIAL_PHASES.FINAL_REVIEW }),
    );
    nav.step = "slides";
    render(<CreateWorkspacePage />);
    expect(screen.getByText("slides-editor")).toBeInTheDocument();
    expect(screen.getByText("tools live:false")).toBeInTheDocument();
  });

  /** Gherkin: review-publish-page-ae0749.feature */
  // Scenario: The old addresses open the page
  it.each(["review", "publish"])(
    "opens the last page from ?step=%s",
    (step) => {
      setWorkflow(
        workflowState({ current_phase: EDITORIAL_PHASES.FINAL_REVIEW }),
      );
      nav.step = step;
      render(<CreateWorkspacePage />);
      expect(screen.getByTestId("review-page")).toBeInTheDocument();
      expect(screen.getByText("team")).toBeInTheDocument();
      expect(screen.queryByText("sidebar")).not.toBeInTheDocument();
    },
  );

  // Scenario: The carousel is not at the final review yet
  it("keeps the ordinary step until the final review", () => {
    setWorkflow(workflowState());
    nav.step = "review";
    render(<CreateWorkspacePage />);
    expect(screen.getByText("workflow-step:review")).toBeInTheDocument();
    expect(screen.queryByTestId("review-page")).not.toBeInTheDocument();
  });

  // Scenario: The run failed
  it("hands the failed run to the last page, with its way out once", () => {
    setWorkflow(
      workflowState({
        current_phase: EDITORIAL_PHASES.FINAL_REVIEW,
        phase_status: WORKFLOW_PHASE_STATUS.FAILED,
      }),
    );
    nav.step = "review";
    setReprocess({ stuckKind: "dead_letter" });
    render(<CreateWorkspacePage />);
    const page = screen.getByTestId("review-page");
    expect(within(page).getByText("retry-card")).toBeInTheDocument();
    expect(screen.getAllByText("reprocess-control")).toHaveLength(1);
  });

  it("retries a failed workflow and opens the outline", async () => {
    const start = setWorkflow(
      workflowState({ phase_status: WORKFLOW_PHASE_STATUS.FAILED }),
    );
    nav.step = "slides";
    render(<CreateWorkspacePage />);
    fireEvent.click(screen.getByText("retry-card"));
    await waitFor(() =>
      expect(nav.push).toHaveBeenCalledWith(
        "/dashboard/create/p1?step=outline",
      ),
    );
    expect(start).toHaveBeenCalledTimes(1);
  });

  /** Scenario: Idle workspace steps hide Reprocessar */
  it.each([
    [EDITORIAL_PHASES.FINAL_REVIEW, CREATE_STEP_IDS.REVIEW],
    [EDITORIAL_PHASES.PUBLISHED, CREATE_STEP_IDS.REVIEW],
  ])("hides idle Reprocessar on the %s step", (phase, step) => {
    setWorkflow(workflowState({ current_phase: phase }));
    nav.step = step;
    setReprocess();
    render(<CreateWorkspacePage />);
    expect(screen.queryByText("reprocess-control")).not.toBeInTheDocument();
  });

  /** Scenario: Idle workspace steps hide Reprocessar */
  it.each([
    { kind: "pending", pending: true, error: null },
    { kind: "error", pending: false, error: "recovery failed" },
  ])("keeps $kind recovery feedback", ({ pending, error }) => {
    setWorkflow(
      workflowState({ current_phase: EDITORIAL_PHASES.FINAL_REVIEW }),
    );
    nav.step = CREATE_STEP_IDS.REVIEW;
    setReprocess({ pending, error });
    render(<CreateWorkspacePage />);
    expect(screen.getByText("reprocess-control")).toBeInTheDocument();
  });

  /** Scenario: Reprocess shows progress after acceptance */
  it("keeps accepted null-stuck progress visible", () => {
    setWorkflow(
      workflowState({ current_phase: EDITORIAL_PHASES.FINAL_REVIEW }),
    );
    nav.step = CREATE_STEP_IDS.REVIEW;
    setReprocess({ progressVisible: true });
    render(<CreateWorkspacePage />);
    expect(screen.getByText("reprocess-control")).toBeInTheDocument();
  });

  /** Scenario: Idle workspace steps hide Reprocessar */
  it("keeps pending recovery feedback of a published carousel", () => {
    setWorkflow(workflowState({ current_phase: EDITORIAL_PHASES.PUBLISHED }));
    nav.step = CREATE_STEP_IDS.REVIEW;
    setReprocess({ pending: true });
    render(<CreateWorkspacePage />);
    expect(screen.getByText("reprocess-control")).toBeInTheDocument();
  });

  /** Scenario: Stuck failed phases keep Reprocessar visible */
  it("renders Reprocessar before the failed workflow content", () => {
    setWorkflow(workflowState({ phase_status: WORKFLOW_PHASE_STATUS.FAILED }));
    nav.step = "slides";
    setReprocess({ stuckKind: "dead_letter" });
    render(<CreateWorkspacePage />);
    const control = screen.getByText("reprocess-control");
    const failure = screen.getByText("retry-card");
    expect(
      control.compareDocumentPosition(failure) &
        Node.DOCUMENT_POSITION_FOLLOWING,
    ).not.toBe(0);
  });

  /** Gherkin: picture-failures-ae0741.feature */
  // Scenario: The notice offers a new try first
  it("renders Reprocessar inside the failed card", () => {
    setWorkflow(workflowState({ phase_status: WORKFLOW_PHASE_STATUS.FAILED }));
    nav.step = "slides";
    setReprocess({ stuckKind: "dead_letter" });
    render(<CreateWorkspacePage />);
    const card = screen.getByTestId("failed-card");
    expect(within(card).getByText("reprocess-control")).toBeInTheDocument();
    expect(screen.getAllByText("reprocess-control")).toHaveLength(1);
  });

  // Scenario: Starting over waits until the page knows of another way
  it.each([true, false])("tells the card that it looks: %s", (checking) => {
    setWorkflow(workflowState({ phase_status: WORKFLOW_PHASE_STATUS.FAILED }));
    nav.step = "slides";
    setReprocess({ checking });
    render(<CreateWorkspacePage />);
    expect(screen.getByTestId("failed-card")).toHaveAttribute(
      "data-checking",
      String(checking),
    );
  });

  // Scenario: The Retry button shows on a failed card
  it("renders Retry inside the failed card", () => {
    setWorkflow(workflowState({ phase_status: WORKFLOW_PHASE_STATUS.FAILED }));
    nav.step = "slides";
    setRetry({ visible: true });
    render(<CreateWorkspacePage />);
    const card = screen.getByTestId("failed-card");
    expect(within(card).getByText("retry-control")).toBeInTheDocument();
    expect(
      within(card).getByRole("button", { name: "startOver" }),
    ).toBeEnabled();
  });

  // Scenario: The Retry button shows on a blocked gate
  it("renders Retry above a blocked gate's phase content", () => {
    setWorkflow(workflowState());
    nav.step = "slides";
    setRetry({ visible: true });
    render(<CreateWorkspacePage />);
    const control = screen.getByText("retry-control");
    const content = screen.getByText("slides-editor");
    expect(
      control.compareDocumentPosition(content) &
        Node.DOCUMENT_POSITION_FOLLOWING,
    ).not.toBe(0);
  });

  // Scenario: The Retry button shows on a rejected carousel
  it("renders Retry on a rejected carousel", () => {
    setWorkflow(
      workflowState({ phase_status: WORKFLOW_PHASE_STATUS.REJECTED }),
    );
    nav.step = "slides";
    setRetry({ visible: true });
    render(<CreateWorkspacePage />);
    expect(screen.getByText("retry-control")).toBeInTheDocument();
  });

  // Scenario: The Retry button is hidden when the capability refuses
  it.each([WORKFLOW_PHASE_STATUS.FAILED, WORKFLOW_PHASE_STATUS.AWAITING_HUMAN])(
    "hides Retry at %s when the capability refuses",
    (phaseStatus) => {
      setWorkflow(workflowState({ phase_status: phaseStatus }));
      nav.step = "slides";
      render(<CreateWorkspacePage />);
      expect(screen.queryByText("retry-control")).not.toBeInTheDocument();
    },
  );

  // Scenario: The Retry button is hidden while Reprocessar is shown
  it.each([WORKFLOW_PHASE_STATUS.FAILED, WORKFLOW_PHASE_STATUS.AWAITING_HUMAN])(
    "never shows Retry together with Reprocessar at %s",
    (phaseStatus) => {
      setWorkflow(workflowState({ phase_status: phaseStatus }));
      nav.step = "slides";
      setReprocess({ stuckKind: "dead_letter" });
      setRetry({ visible: true });
      render(<CreateWorkspacePage />);
      expect(screen.getByText("reprocess-control")).toBeInTheDocument();
      expect(screen.queryByText("retry-control")).not.toBeInTheDocument();
    },
  );

  // Scenario: A 202 shows the accepted toast
  it("sends the click to the retry action", () => {
    setWorkflow(workflowState({ phase_status: WORKFLOW_PHASE_STATUS.FAILED }));
    nav.step = "slides";
    setRetry({ visible: true });
    render(<CreateWorkspacePage />);
    fireEvent.click(screen.getByText("retry-control"));
    expect(retryAction).toHaveBeenCalledOnce();
  });

  // Scenario: The accepted toast outlives the button
  it("shows the toast with no button, and dismisses it", () => {
    setWorkflow(
      workflowState({ phase_status: WORKFLOW_PHASE_STATUS.IN_PROGRESS }),
    );
    nav.step = "slides";
    setRetry({ toast: { id: 1, message: "accepted", variant: "success" } });
    render(<CreateWorkspacePage />);
    expect(screen.queryByText("retry-control")).not.toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("accepted");
    fireEvent.click(screen.getByRole("button", { name: "Dismiss" }));
    expect(dismissToast).toHaveBeenCalledOnce();
  });

  // Scenario: The pending button stays while the request runs
  it("disables Start over while the Retry request runs", () => {
    setWorkflow(workflowState({ phase_status: WORKFLOW_PHASE_STATUS.FAILED }));
    nav.step = "slides";
    setRetry({ visible: true, pending: true });
    render(<CreateWorkspacePage />);
    expect(screen.getByRole("button", { name: "startOver" })).toBeDisabled();
  });

  // Scenario: The capability is read again when the carousel changes
  it("gives the retry hook the workflow state", () => {
    const state = workflowState({ lock_version: 7 });
    setWorkflow(state);
    nav.step = "slides";
    render(<CreateWorkspacePage />);
    expect(hooks.retryOptions).toHaveBeenCalledWith(
      expect.objectContaining({
        projectId: "p1",
        enabled: true,
        workflowState: state,
      }),
    );
  });

  // Scenario: Start over still works
  it("keeps Start over restarting the workflow", async () => {
    const start = setWorkflow(
      workflowState({ phase_status: WORKFLOW_PHASE_STATUS.FAILED }),
    );
    nav.step = "slides";
    render(<CreateWorkspacePage />);
    fireEvent.click(screen.getByRole("button", { name: "startOver" }));
    await waitFor(() => expect(start).toHaveBeenCalledOnce());
  });
});

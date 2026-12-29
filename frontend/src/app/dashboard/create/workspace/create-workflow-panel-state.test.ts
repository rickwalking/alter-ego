import { act, renderHook } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  EDITORIAL_PHASES,
  EDITORIAL_WORKFLOW_STATUS,
  EDITORIAL_WORKFLOW_TRANSPORT_MODE,
} from "@/constants/editorial-workflow";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import { CREATE_STEP_IDS } from "@/app/dashboard/create/step-ids";
import type { EditorialWorkflowState } from "@/modules/publishing";
import {
  stepVisibility,
  useWorkflowFeedback,
  useWorkflowLifecycle,
  type CreateWorkflowApi,
} from "./create-workflow-panel-state";

vi.mock("next-intl", () => ({
  useTranslations: () => (key: string) => key,
}));

const baseState: EditorialWorkflowState = {
  project_id: "p1",
  current_phase: EDITORIAL_PHASES.CONTENT,
  phase_status: WORKFLOW_PHASE_STATUS.AWAITING_HUMAN,
  research_findings: [],
  outline: [],
  slide_drafts: [{ slide_index: 1, slide_type: "hook", title: "Hook" }],
  status: "draft",
  lock_version: 3,
};

function buildWorkflow(
  overrides: Partial<CreateWorkflowApi> = {},
): CreateWorkflowApi {
  return {
    state: baseState,
    phaseEvents: [],
    loading: false,
    error: null,
    transportMode: EDITORIAL_WORKFLOW_TRANSPORT_MODE.SSE,
    reconnectLiveUpdates: vi.fn(),
    start: vi.fn(() => Promise.resolve(baseState)),
    resume: vi.fn(() => Promise.resolve(baseState)),
    refreshState: vi.fn(() => Promise.resolve(baseState)),
    approve: vi.fn(() => Promise.resolve(baseState)),
    revise: vi.fn(() => Promise.resolve(baseState)),
    awaitingHumanReview: true,
    hasActiveWorkflow: false,
    settling: false,
    runningAction: null,
    ...overrides,
  };
}

const startInput = { topic: "AI", audience: "devs", brief: "b" };

describe("useWorkflowLifecycle", () => {
  it("starts the workflow once when auto-start is on", () => {
    const workflow = buildWorkflow();
    const { rerender } = renderHook(() =>
      useWorkflowLifecycle(
        workflow,
        { autoStart: true, input: startInput },
        undefined,
      ),
    );
    rerender();
    expect(workflow.start).toHaveBeenCalledTimes(1);
    expect(workflow.start).toHaveBeenCalledWith({ ...startInput, sources: [] });
  });

  it("does not start when a workflow is already active", () => {
    const workflow = buildWorkflow({ hasActiveWorkflow: true });
    renderHook(() =>
      useWorkflowLifecycle(
        workflow,
        { autoStart: true, input: startInput },
        undefined,
      ),
    );
    expect(workflow.start).not.toHaveBeenCalled();
  });

  it("reports an approved publish", () => {
    const onPublished = vi.fn();
    const workflow = buildWorkflow({
      state: {
        ...baseState,
        workflow_status: EDITORIAL_WORKFLOW_STATUS.APPROVED_FOR_PUBLISH,
      },
    });
    renderHook(() =>
      useWorkflowLifecycle(workflow, { input: startInput }, onPublished),
    );
    expect(onPublished).toHaveBeenCalledTimes(1);
    expect(workflow.start).not.toHaveBeenCalled();
  });
});

describe("useWorkflowFeedback", () => {
  it("requires feedback before revising", () => {
    const revise = vi.fn(() => Promise.resolve(baseState));
    const { result } = renderHook(() => useWorkflowFeedback(baseState, revise));
    act(() => result.current.handleRevise());
    expect(result.current.feedbackError).toBe("feedback.required");
    expect(revise).not.toHaveBeenCalled();
  });

  it("sends feedback back to the chosen phase at final review", async () => {
    const revise = vi.fn(() => Promise.resolve(baseState));
    const state = {
      ...baseState,
      current_phase: EDITORIAL_PHASES.FINAL_REVIEW,
    };
    const { result } = renderHook(() => useWorkflowFeedback(state, revise));
    act(() => result.current.setFeedback("  tighten slide 2  "));
    await act(() => {
      result.current.handleRevise();
      return Promise.resolve();
    });
    expect(revise).toHaveBeenCalledWith("tighten slide 2", {
      targetPhase: EDITORIAL_PHASES.CONTENT,
    });
    expect(result.current.feedback).toBe("");
    expect(result.current.feedbackError).toBeNull();
  });

  it("revises without a target phase outside final review", async () => {
    const revise = vi.fn(() => Promise.resolve(baseState));
    const { result } = renderHook(() => useWorkflowFeedback(baseState, revise));
    act(() => result.current.setFeedback("shorter"));
    await act(() => {
      result.current.handleRevise();
      return Promise.resolve();
    });
    expect(revise).toHaveBeenCalledWith("shorter", undefined);
  });

  // Scenario: What is typed while a request is sent stays
  it("keeps what was typed while the request was being sent", async () => {
    const sending = Promise.withResolvers<EditorialWorkflowState>();
    const revise = vi.fn(() => sending.promise);
    const { result } = renderHook(() => useWorkflowFeedback(baseState, revise));
    act(() => result.current.setFeedback("shorter"));
    act(() => result.current.handleRevise());
    act(() => result.current.setFeedback("and a new title"));
    await act(() => {
      sending.resolve(baseState);
      return Promise.resolve();
    });
    expect(result.current.feedback).toBe("and a new title");
  });

  // Scenario: A request that failed can be sent again
  it("keeps the request when it could not be sent", async () => {
    const revise = vi.fn(() => Promise.reject(new Error("down")));
    const { result } = renderHook(() => useWorkflowFeedback(baseState, revise));
    act(() => result.current.setFeedback("shorter"));
    await act(() => {
      result.current.handleRevise();
      return Promise.resolve();
    });
    expect(result.current.feedback).toBe("shorter");
  });

  // Scenario: Another version of the texts while the design check holds the pictures
  it("goes back to the texts from the design step", () => {
    const revise = vi.fn(() => Promise.resolve(baseState));
    const state = { ...baseState, current_phase: EDITORIAL_PHASES.DESIGN };
    const { result } = renderHook(() => useWorkflowFeedback(state, revise));
    act(() => result.current.setFeedback("shorter"));
    act(() => result.current.handleRevise());
    expect(revise).toHaveBeenCalledWith("shorter", {
      targetPhase: EDITORIAL_PHASES.CONTENT,
    });
  });
});

describe("stepVisibility", () => {
  it("leaves the review of the live slides to the editor", () => {
    const view = stepVisibility(
      baseState,
      {
        viewStepId: CREATE_STEP_IDS.SLIDES,
        workflowStepId: CREATE_STEP_IDS.SLIDES,
      },
      true,
    );
    expect(view).toMatchObject({
      isHistoricalStep: false,
      isLiveStep: true,
      showLiveControls: true,
      showPhaseReview: false,
    });
  });

  it("shows a past step read-only", () => {
    const view = stepVisibility(
      baseState,
      {
        viewStepId: CREATE_STEP_IDS.RESEARCH,
        workflowStepId: CREATE_STEP_IDS.SLIDES,
      },
      true,
    );
    expect(view.isHistoricalStep).toBe(true);
    expect(view.isLiveStep).toBe(false);
  });

  it("shows nothing to review before a workflow exists", () => {
    const view = stepVisibility(
      null,
      {
        viewStepId: CREATE_STEP_IDS.SLIDES,
        workflowStepId: CREATE_STEP_IDS.SLIDES,
      },
      false,
    );
    expect(view.isHistoricalStep).toBe(false);
    expect(view.showPhaseReview).toBe(false);
  });
});

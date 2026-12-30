import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  EDITORIAL_PHASES,
  EDITORIAL_WORKFLOW_SSE_EVENTS,
  EDITORIAL_WORKFLOW_STATUS,
} from "@/constants/editorial-workflow";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import { authenticatedFetch } from "@/lib/authenticated-fetch";
import type { EditorialWorkflowState } from "@/modules/editorial";
import {
  applyWorkflowEvent,
  type StreamEventContext,
} from "@/modules/editorial/workspace/lib/workflow-stream-events";
import { useEditorialWorkflow } from "./use-editorial-workflow";

/** What the page knows after an approval (approve-opens-publishing-ae0811.feature). */
vi.mock("@/lib/authenticated-fetch", () => ({ authenticatedFetch: vi.fn() }));

const PROJECT = "project-1";
const VERSION_BEFORE = 4;

function finalReview(
  overrides: Partial<EditorialWorkflowState> = {},
): EditorialWorkflowState {
  return {
    project_id: PROJECT,
    current_phase: EDITORIAL_PHASES.FINAL_REVIEW,
    phase_status: WORKFLOW_PHASE_STATUS.AWAITING_HUMAN,
    research_findings: [],
    outline: [],
    slide_drafts: [],
    status: "draft",
    lock_version: VERSION_BEFORE,
    ...overrides,
  };
}

function answer(state: EditorialWorkflowState): Response {
  return { ok: true, json: () => Promise.resolve(state) } as Response;
}

beforeEach(() => vi.stubGlobal("EventSource", undefined));
afterEach(() => vi.unstubAllGlobals());

describe("An older answer", () => {
  // Scenario: An older answer does not undo the approval
  it("does not bring the decision back", async () => {
    const running = finalReview({
      phase_status: WORKFLOW_PHASE_STATUS.IN_PROGRESS,
      lock_version: VERSION_BEFORE + 1,
    });
    const late = Promise.withResolvers<Response>();
    vi.mocked(authenticatedFetch)
      .mockReturnValueOnce(late.promise)
      .mockResolvedValue(answer(running));
    const { result, unmount } = renderHook(() =>
      useEditorialWorkflow(PROJECT, { initialFetch: false }),
    );

    act(() => void result.current.refreshState());
    await act(() => result.current.refreshState());
    await act(async () => {
      late.resolve(answer(finalReview()));
      await late.promise;
    });

    await waitFor(() =>
      expect(result.current.state?.phase_status).toBe(
        WORKFLOW_PHASE_STATUS.IN_PROGRESS,
      ),
    );
    expect(result.current.awaitingHumanReview).toBe(false);
    unmount();
  });
});

function context(known: EditorialWorkflowState): StreamEventContext {
  return {
    projectId: PROJECT,
    setState: vi.fn(),
    setPhaseEvents: vi.fn(),
    setError: vi.fn(),
    refreshState: vi.fn(() => Promise.resolve(null)),
    workflowStateRef: { current: known },
    phaseStatusRef: { current: known.phase_status },
  };
}

const APPROVED_EVENT = {
  event: EDITORIAL_WORKFLOW_SSE_EVENTS.PHASE_CHANGED,
  phase: EDITORIAL_PHASES.FINAL_REVIEW,
  phase_status: WORKFLOW_PHASE_STATUS.APPROVED,
};

describe("An approval told by the live events", () => {
  // Scenario: An approval the page did not expect is read again
  it("is read again when the page still waited for the decision", () => {
    const ctx = context(finalReview());
    applyWorkflowEvent(APPROVED_EVENT, ctx);

    expect(ctx.refreshState).toHaveBeenCalledTimes(1);
    expect(ctx.setState).not.toHaveBeenCalled();
  });

  it("is taken as it is when the page knows that it may be published", () => {
    const ctx = context(
      finalReview({
        phase_status: WORKFLOW_PHASE_STATUS.APPROVED,
        workflow_status: EDITORIAL_WORKFLOW_STATUS.APPROVED_FOR_PUBLISH,
      }),
    );
    applyWorkflowEvent(APPROVED_EVENT, ctx);

    expect(ctx.refreshState).not.toHaveBeenCalled();
    expect(ctx.setState).toHaveBeenCalledTimes(1);
  });
});

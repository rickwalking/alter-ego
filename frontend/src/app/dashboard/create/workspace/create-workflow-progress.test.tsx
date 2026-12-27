/**
 * Gherkin: tests/features/agent-status-ae0739.feature,
 * tests/features/workflow-stream-recovery-ae0440.feature and
 * tests/features/true-states-ae0718.feature.
 */
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import type { EditorialWorkflowState } from "@/modules/publishing";
import { CreateWorkflowProgress } from "./create-workflow-progress";
import { slidesWithoutPicture } from "./live-pictures";

const drawn = {
  phase: "generating_images",
  label: "Generating 2 slide images in parallel",
  current: 1,
  total: 2,
  slides: [
    { number: 1, status: "done" },
    { number: 2, status: "in_flight" },
  ],
};

function state(
  overrides: Partial<EditorialWorkflowState>,
): EditorialWorkflowState {
  return {
    project_id: "p1",
    current_phase: "images",
    phase_status: WORKFLOW_PHASE_STATUS.IN_PROGRESS,
    research_findings: [],
    outline: [],
    slide_drafts: [],
    status: "draft",
    phase_progress: drawn,
    ...overrides,
  };
}

describe("the list of the pictures", () => {
  // Scenario: Image progress is shown while the images phase runs
  // Scenario: Progress without a phase tag is shown for the running phase
  it.each([
    [{ current_phase: "images" }],
    [{ current_phase: "design" }],
    [{ phase_progress: { ...drawn, phase: undefined } }],
  ])("is shown while they are drawn, for %j", (given) => {
    render(<CreateWorkflowProgress state={state(given)} />);
    expect(screen.getByTestId("phase-slide-1")).toHaveAttribute(
      "data-status",
      "done",
    );
    expect(screen.getByTestId("phase-slide-2")).toHaveAttribute(
      "data-status",
      "in_flight",
    );
  });

  it("does not repeat the words of the box above it", () => {
    render(<CreateWorkflowProgress state={state({})} />);
    expect(screen.queryByText(drawn.label)).toBeNull();
  });

  // Scenario: An approved project shows no stale "in progress" panel
  // Scenario: Image progress of a past phase is not shown as live work
  // Scenario: A carousel that waits in line makes nothing yet
  // Scenario: A step without pictures to make shows no count of them
  it.each<[string, Partial<EditorialWorkflowState>]>([
    ["the run is over", { phase_status: WORKFLOW_PHASE_STATUS.APPROVED }],
    ["the texts are written", { current_phase: "content" }],
    ["it waits for its turn", { waiting_ahead: 1 }],
    ["there is nothing to draw", { phase_progress: { ...drawn, slides: [] } }],
    [
      "another step tells it",
      { phase_progress: { ...drawn, phase: "outline" } },
    ],
    [
      "every picture ended before",
      {
        phase_progress: { ...drawn, slides: [{ number: 1, status: "done" }] },
      },
    ],
    ["nothing was told", { phase_progress: null }],
    [
      "the label is missing",
      { phase_progress: { ...drawn, label: undefined } },
    ],
    ["the label is not a text", { phase_progress: { ...drawn, label: 42 } }],
  ])("is not shown when %s", (_reason, given) => {
    const { container } = render(
      <CreateWorkflowProgress state={state(given)} />,
    );
    expect(container).toBeEmptyDOMElement();
  });

  it("is not shown without a state", () => {
    const { container } = render(<CreateWorkflowProgress state={null} />);
    expect(container).toBeEmptyDOMElement();
  });
});

describe("slidesWithoutPicture", () => {
  const slides = [
    { number: 1, status: "done" },
    { number: 3, status: "failed" },
  ];

  // Scenario: The failure names the pictures that failed
  it("names the slides that failed in the pictures' step", () => {
    const failed = state({
      current_phase: "images",
      phase_status: WORKFLOW_PHASE_STATUS.FAILED,
      phase_progress: { phase: "generating_images", label: "Pictures", slides },
    });
    expect(slidesWithoutPicture(failed)).toEqual([3]);
  });

  it("names none for another step, or without progress", () => {
    const other = state({
      current_phase: "content",
      phase_progress: { phase: "generating_images", label: "Pictures", slides },
    });
    expect(slidesWithoutPicture(other)).toEqual([]);
    expect(slidesWithoutPicture(null)).toEqual([]);
    expect(
      slidesWithoutPicture(
        state({
          current_phase: "images",
          phase_progress: { phase: "generating_images", label: "Pictures" },
        }),
      ),
    ).toEqual([]);
  });
});

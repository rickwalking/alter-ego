import { describe, expect, it, vi, type Mock } from "vitest";
import { fireEvent, render, screen } from "@/test/utils";
import type { EditorialWorkflowState } from "@/modules/publishing";
import { ApproveWithReason } from "./approve-with-reason";
import { QualityTab } from "./final-review-quality-tab";

/** Gherkin: tests/features/final-review-with-reason-ae0724.feature. */

const APPROVE = "Approve with this reason";

function state(
  scores: Record<string, unknown>,
  phase = "final_review",
): EditorialWorkflowState {
  const held: Record<string, unknown> = {
    rubric_name: "QA",
    overall_score: 60,
    passed: false,
    person_may_approve: true,
    criteria: [{ id: "c", name: "C", score: 60, threshold: 70 }],
    ...scores,
  };
  return {
    project_id: "p1",
    current_phase: phase,
    phase_status: "awaiting_human",
    rubric_scores: held,
  } as EditorialWorkflowState;
}

function show(given: EditorialWorkflowState | null, disabled = false): Mock {
  const onApprove = vi.fn();
  render(
    <ApproveWithReason
      state={given}
      disabled={disabled}
      onApprove={onApprove}
    />,
  );
  return onApprove;
}

function write(reason: string): void {
  fireEvent.change(screen.getByLabelText("Why is this carousel ready?"), {
    target: { value: reason },
  });
}

describe("ApproveWithReason", () => {
  /**
   * Scenario: The reason is offered after two failed reviews
   * Scenario: The reason is sent with the approval
   */
  it("waits for a reason and sends it", () => {
    const onApprove = show(state({}));
    expect(screen.getByRole("button", { name: APPROVE })).toBeDisabled();
    write("   too few   ");
    expect(screen.getByRole("button", { name: APPROVE })).toBeDisabled();
    write("  The broker checked it.  ");
    fireEvent.click(screen.getByRole("button", { name: APPROVE }));
    expect(onApprove).toHaveBeenCalledExactlyOnceWith("The broker checked it.");
  });

  it("waits while a run or an unsaved text blocks the approval", () => {
    show(state({}), true);
    write("The broker checked it.");
    expect(screen.getByRole("button", { name: APPROVE })).toBeDisabled();
  });

  /** Scenario: The reason is not offered earlier */
  it.each([
    ["one review failed", state({ person_may_approve: false })],
    ["the scores pass", state({ passed: true })],
    ["the text is not scored", state({ criteria: undefined })],
    ["it is another step", state({}, "images")],
    ["there is no carousel", null],
  ])("offers nothing when %s", (_case, given) => {
    show(given);
    expect(screen.queryByRole("button", { name: APPROVE })).toBeNull();
  });

  /** Scenario: The reason is shown with the scores */
  it.each([
    [{ reason: "The broker checked it." }, 1],
    [undefined, 0],
  ])("shows the stored reason %j", (approved, shown) => {
    render(
      <QualityTab state={state({ approved_with: approved })} emptyText="-" />,
    );
    expect(
      screen.queryAllByText(
        "Approved below the minimum by a person: The broker checked it.",
      ),
    ).toHaveLength(shown);
  });
});

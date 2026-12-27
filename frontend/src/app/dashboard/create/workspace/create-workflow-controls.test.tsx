import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@/test/utils";
import type { CreateWorkflowControlsProps } from "@/modules/editorial";
import { CreateWorkflowControls } from "./create-workflow-controls";

function props(
  overrides: Partial<CreateWorkflowControlsProps> = {},
): CreateWorkflowControlsProps {
  return {
    state: {
      project_id: "p1",
      current_phase: "outline",
      phase_status: "awaiting_human",
    } as CreateWorkflowControlsProps["state"],
    showLiveControls: true,
    loading: false,
    feedback: "",
    setFeedback: vi.fn(),
    feedbackError: null,
    setFeedbackError: vi.fn(),
    sendBackTarget: "content",
    setSendBackTarget: vi.fn(),
    handleRevise: vi.fn(),
    approve: vi.fn(),
    presentationApproveBlocked: false,
    ...overrides,
  };
}

describe("the decision of a step", () => {
  it("approves, or asks for another version", () => {
    const current = props();
    render(<CreateWorkflowControls {...current} />);
    fireEvent.click(screen.getByRole("button", { name: "Approve Phase" }));
    fireEvent.click(screen.getByRole("button", { name: "Request revision" }));
    expect(current.approve).toHaveBeenCalledTimes(1);
    expect(current.handleRevise).toHaveBeenCalledTimes(1);
  });

  it("says why the approval is closed", () => {
    render(
      <CreateWorkflowControls
        {...props({ presentationApproveBlocked: true })}
      />,
    );
    expect(
      screen.getByRole("button", { name: "Approve Phase" }),
    ).toBeDisabled();
    expect(
      screen.getByRole("button", { name: "Request revision" }),
    ).toBeEnabled();
  });

  it("closes both while something runs, and says so", () => {
    render(<CreateWorkflowControls {...props({ loading: true })} />);
    for (const button of screen.getAllByRole("button")) {
      expect(button).toBeDisabled();
    }
    expect(screen.getByRole("status")).toBeInTheDocument();
  });

  it("shows no wish field for a step that is not decided now", () => {
    render(<CreateWorkflowControls {...props({ showLiveControls: false })} />);
    expect(screen.queryByRole("textbox")).toBeNull();
  });
});

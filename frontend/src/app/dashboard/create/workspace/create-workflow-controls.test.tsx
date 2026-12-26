import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@/test/utils";
import companyEn from "@/i18n/locales/company/en.json";
import companyPt from "@/i18n/locales/company/pt.json";
import type { CreateWorkflowControlsProps } from "@/modules/editorial";
import { CreateWorkflowControls } from "./create-workflow-controls";

/** Gherkin: tests/features/final-review-copy-edit-ae0505.feature. */

const COPY_NOTE =
  "Save or discard the caption or LinkedIn edit before approving or requesting changes.";

function props(
  overrides: Partial<CreateWorkflowControlsProps> = {},
): CreateWorkflowControlsProps {
  return {
    state: {
      project_id: "p1",
      current_phase: "final_review",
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
    contentHasEdits: false,
    contentSlides: [],
    personaApproveBlocked: false,
    presentationApproveBlocked: false,
    editBudgetBlocked: false,
    designReviseBlocked: false,
    showPublishLink: false,
    ...overrides,
  };
}

describe("CreateWorkflowControls copy guard (AE-0505)", () => {
  /** Scenario: Approve and send back wait for unsaved or saving texts */
  it("blocks approve and send back while a review text is busy", () => {
    const current = props({ copyBlocked: true });
    render(<CreateWorkflowControls {...current} />);

    expect(
      screen.getByRole("button", { name: "Approve Phase" }),
    ).toBeDisabled();
    expect(
      screen.getByRole("button", { name: "Request revision" }),
    ).toBeDisabled();
    expect(screen.getByText(COPY_NOTE)).toBeInTheDocument();
  });

  /** Scenario: Approve and send back wait for unsaved or saving texts */
  it("lets approve and send back through once the texts are saved", () => {
    const current = props({ copyBlocked: false });
    render(<CreateWorkflowControls {...current} />);

    fireEvent.click(screen.getByRole("button", { name: "Approve Phase" }));
    fireEvent.click(screen.getByRole("button", { name: "Request revision" }));
    expect(current.approve).toHaveBeenCalledTimes(1);
    expect(current.handleRevise).toHaveBeenCalledTimes(1);
    expect(screen.queryByText(COPY_NOTE)).not.toBeInTheDocument();
  });
});

/** Gherkin: tests/features/files-after-final-approval-ae0704.feature. */
describe("CreateWorkflowControls once the carousel is ready", () => {
  const finished = props({ showLiveControls: false, showPublishLink: true });

  /** Scenario: The final approval ends while the page is open */
  it("shows the way to the files instead of the buttons", () => {
    render(<CreateWorkflowControls {...finished} />);

    expect(screen.getByRole("status")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open Publish" })).toHaveAttribute(
      "href",
      "/dashboard/create/p1/publish",
    );
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });

  /** Scenario: The final approval ends while the page is open */
  it("keeps the buttons while something still runs or waits", () => {
    const { rerender } = render(
      <CreateWorkflowControls {...finished} loading />,
    );
    expect(screen.getAllByRole("button")).toHaveLength(2);
    rerender(<CreateWorkflowControls {...finished} showLiveControls />);
    expect(screen.getAllByRole("button")).toHaveLength(2);
  });

  /** Scenario: A company finishes a carousel */
  it.each([
    [companyEn, /files.*download/i, /publish|public site/i],
    [companyPt, /arquivos.*baixad/i, /publica|site p/i],
  ])("speaks of files in a company studio", (messages, files, publishing) => {
    const text = messages.editorialWorkflow.publishReady;
    expect(text).toMatch(files);
    expect(text).not.toMatch(publishing);
  });
});

/** Gherkin: tests/features/final-review-with-reason-ae0724.feature. */
describe("CreateWorkflowControls after two failed reviews", () => {
  /** Scenario: The reason is sent with the approval */
  it("approves with the written reason", () => {
    const scores: Record<string, unknown> = {
      overall_score: 60,
      passed: false,
      person_may_approve: true,
      criteria: [],
    };
    const current = props();
    const state = {
      ...current.state,
      rubric_scores: scores,
    } as CreateWorkflowControlsProps["state"];
    render(<CreateWorkflowControls {...current} state={state} />);

    fireEvent.change(screen.getByLabelText("Why is this carousel ready?"), {
      target: { value: "The broker checked it." },
    });
    fireEvent.click(
      screen.getByRole("button", { name: "Approve with this reason" }),
    );
    expect(current.approve).toHaveBeenCalledExactlyOnceWith({
      approvalReason: "The broker checked it.",
    });
  });
});

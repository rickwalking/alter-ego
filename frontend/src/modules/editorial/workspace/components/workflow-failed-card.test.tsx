import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { WorkflowFailedCard } from "./workflow-failed-card";

describe("WorkflowFailedCard", () => {
  /**
   * Given the editorial workflow has phase_status "failed"
   * And current_phase is "content"
   * When the workspace page renders
   * Then a prominent error card is displayed
   * And the card shows "Content failed"
   * And the card shows the backend error message
   * And a "Retry Workflow" button is visible
   */
  // Scenario: Failed phase shows error card on workspace
  it("renders the failed phase label and backend error message", () => {
    render(
      <WorkflowFailedCard
        currentPhase="content"
        errorMessage="Invalid JSON response from LLM"
        onRetry={vi.fn()}
        isRetrying={false}
      />,
    );

    expect(screen.getByRole("alert")).toBeInTheDocument();
    expect(screen.getByText("Content failed")).toBeInTheDocument();
    expect(
      screen.getByText("Invalid JSON response from LLM"),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Retry Workflow" }),
    ).toBeInTheDocument();
  });

  /**
   * Falls back to the raw phase id when no i18n label exists.
   */
  // Scenario: Failed phase shows error card on workspace
  it("falls back to the raw phase id for unmapped phases", () => {
    render(
      <WorkflowFailedCard
        currentPhase="unknown_phase"
        errorMessage={null}
        onRetry={vi.fn()}
        isRetrying={false}
      />,
    );

    expect(screen.getByText("unknown_phase failed")).toBeInTheDocument();
  });

  /**
   * The error detail block is omitted when no message is present.
   */
  // Scenario: Failed phase shows error card on workspace
  it("omits the error detail block when errorMessage is absent", () => {
    render(
      <WorkflowFailedCard
        currentPhase="content"
        errorMessage={undefined}
        onRetry={vi.fn()}
        isRetrying={false}
      />,
    );

    expect(screen.queryByText("Error details")).not.toBeInTheDocument();
  });

  /**
   * When the user clicks "Retry Workflow"
   * Then the workflow start() is called with the project's inputs
   */
  // Scenario: Retry button restarts the workflow
  it("calls onRetry when the retry button is clicked", async () => {
    const onRetry = vi.fn();
    const user = userEvent.setup();
    render(
      <WorkflowFailedCard
        currentPhase="content"
        errorMessage="boom"
        onRetry={onRetry}
        isRetrying={false}
      />,
    );

    await user.click(screen.getByRole("button", { name: "Retry Workflow" }));

    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  /**
   * And the button is disabled while retrying
   */
  // Scenario: Retry button restarts the workflow
  it("disables the retry button and shows the retrying label while in-flight", () => {
    render(
      <WorkflowFailedCard
        currentPhase="content"
        errorMessage="boom"
        onRetry={vi.fn()}
        isRetrying
      />,
    );

    const button = screen.getByRole("button");
    expect(button).toBeDisabled();
    expect(screen.getByText("Restarting workflow…")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Retry Workflow" }),
    ).not.toBeInTheDocument();
  });

  /**
   * A disabled button cannot trigger onRetry (idempotency at the UI layer).
   */
  // Scenario: Retry button restarts the workflow
  it("does not call onRetry when disabled and clicked", async () => {
    const onRetry = vi.fn();
    const user = userEvent.setup();
    render(
      <WorkflowFailedCard
        currentPhase="content"
        errorMessage="boom"
        onRetry={onRetry}
        isRetrying
      />,
    );

    await user.click(screen.getByRole("button"));

    expect(onRetry).not.toHaveBeenCalled();
  });

  // Scenario: The Retry button shows on a failed card
  it("shows the recovery action next to a secondary Start over", async () => {
    const onRetry = vi.fn();
    const user = userEvent.setup();
    render(
      <WorkflowFailedCard
        currentPhase="content"
        errorMessage="boom"
        onRetry={onRetry}
        isRetrying={false}
        recoveryAction={<button type="button">Retry</button>}
        restartLabel="Start over"
      />,
    );

    const retry = screen.getByRole("button", { name: "Retry" });
    const startOver = screen.getByRole("button", { name: "Start over" });
    expect(
      retry.compareDocumentPosition(startOver) &
        Node.DOCUMENT_POSITION_FOLLOWING,
    ).not.toBe(0);
    expect(startOver).not.toHaveClass("bg-gradient-to-r");
    await user.click(startOver);
    expect(onRetry).toHaveBeenCalledOnce();
  });

  // Scenario: Start over is the primary action when Retry is not offered
  it("makes Start over the primary button without a recovery action", () => {
    render(
      <WorkflowFailedCard
        currentPhase="content"
        errorMessage="boom"
        onRetry={vi.fn()}
        isRetrying={false}
        recoveryAction={null}
        restartLabel="Start over"
      />,
    );

    expect(screen.getByRole("button", { name: "Start over" })).toHaveClass(
      "bg-gradient-to-r",
    );
  });

  // Scenario: The pending button stays while the request runs
  it("disables Start over while a retry is pending", () => {
    render(
      <WorkflowFailedCard
        currentPhase="content"
        errorMessage="boom"
        onRetry={vi.fn()}
        isRetrying={false}
        restartLabel="Start over"
        restartDisabled
      />,
    );

    expect(screen.getByRole("button", { name: "Start over" })).toBeDisabled();
  });

  // Scenario: The failure names the pictures that failed
  // Scenario: A failure with named slides does not ask to start over
  it("names the slides whose picture was not made", () => {
    render(
      <WorkflowFailedCard
        currentPhase="images"
        errorMessage={null}
        onRetry={vi.fn()}
        isRetrying={false}
        slidesWithoutPicture={[3, 6]}
        recoveryAction={<button type="button">Retry</button>}
        restartLabel="Start over"
      />,
    );
    expect(screen.getByText(/# pictures were not made/)).toBeInTheDocument();
    expect(
      screen.getByText(/The pictures of slides 3, 6 .* Try again:/),
    ).toBeInTheDocument();
    expect(screen.queryByText(/from the beginning/)).not.toBeInTheDocument();
    expect(screen.queryByText("Workflow failed")).not.toBeInTheDocument();
  });

  /** Gherkin: picture-failures-ae0741.feature */
  // Scenario: Starting over waits until the page knows of another way
  it("does not offer to start over while it looks for another way", () => {
    const card = (checkingRecovery: boolean): React.ReactElement => (
      <WorkflowFailedCard
        currentPhase="images"
        errorMessage={null}
        onRetry={vi.fn()}
        isRetrying={false}
        slidesWithoutPicture={[3]}
        restartLabel="Start over"
        checkingRecovery={checkingRecovery}
      />
    );
    const { rerender } = render(card(true));
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("Checking how to try");
    expect(screen.queryByText(/Try again:/)).not.toBeInTheDocument();
    rerender(card(false));
    expect(screen.getByRole("button", { name: "Start over" })).not.toHaveClass(
      "bg-gradient-to-r",
    );
  });

  it("says nothing of pictures when none failed", () => {
    render(
      <WorkflowFailedCard
        currentPhase="images"
        errorMessage={null}
        onRetry={vi.fn()}
        isRetrying={false}
      />,
    );
    expect(screen.queryByText(/not made/)).not.toBeInTheDocument();
  });
});

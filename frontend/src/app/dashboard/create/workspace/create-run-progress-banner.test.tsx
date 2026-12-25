/**
 * Scenarios: backend/tests/features/carousel_run_progress_reaper.feature
 * - User sees a live in-progress banner during a revision
 * - The banner is never permanent ("Check again" past the threshold)
 */
import { describe, it, expect, vi, afterEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { CreateRunProgressBanner } from "./create-run-progress-banner";
import {
  EDITORIAL_RUN_CHECK_AGAIN_AFTER_MS,
  EDITORIAL_RUN_REFRESH_MS,
  EDITORIAL_RUN_STAGES,
} from "@/constants/editorial-workflow";

vi.mock("next-intl", () => ({
  useTranslations:
    () =>
    (key: string, params?: Record<string, unknown>): string =>
      params ? `${key}:${JSON.stringify(params)}` : key,
}));

function isoMinutesAgo(minutes: number): string {
  return new Date(Date.now() - minutes * 60_000).toISOString();
}

afterEach(() => {
  vi.useRealTimers();
});

describe("CreateRunProgressBanner", () => {
  it("shows phase, stage, start time, and elapsed time", () => {
    render(
      <CreateRunProgressBanner
        currentPhase="content"
        runStartedAt={isoMinutesAgo(2)}
        runStage={EDITORIAL_RUN_STAGES.VALIDATING}
        onCheckAgain={() => undefined}
      />,
    );
    const banner = screen.getByTestId("run-progress-banner");
    expect(banner).toHaveTextContent('phaseAfter:{"phase":"content"}');
    expect(banner).toHaveTextContent("stage.validating");
    expect(banner).toHaveTextContent("startedAt:");
    expect(banner).toHaveTextContent('elapsed:{"minutes":2');
    expect(banner).toHaveTextContent("actionsDisabled");
    expect(banner).toHaveAttribute("role", "status");
  });

  // Scenario: The banner names the phase that is running
  it("names the next phase after an approval", () => {
    render(
      <CreateRunProgressBanner
        currentPhase="research"
        runningAction="approve"
        onCheckAgain={() => undefined}
      />,
    );
    const banner = screen.getByTestId("run-progress-banner");
    expect(banner).toHaveTextContent("titleApprove");
    expect(banner).toHaveTextContent('phaseNext:{"phase":"outline"}');
    expect(banner).not.toHaveTextContent('"phase":"research"');
  });

  it("names the current phase during a revision", () => {
    render(
      <CreateRunProgressBanner
        currentPhase="research"
        runningAction="revise"
        onCheckAgain={() => undefined}
      />,
    );
    const banner = screen.getByTestId("run-progress-banner");
    expect(banner).toHaveTextContent('phaseRevising:{"phase":"research"}');
  });

  it("hides Check again for a fresh run", () => {
    render(
      <CreateRunProgressBanner
        currentPhase="content"
        runStartedAt={isoMinutesAgo(1)}
        runStage={null}
        onCheckAgain={() => undefined}
      />,
    );
    expect(screen.queryByText("checkAgain")).toBeNull();
  });

  it("offers Check again past the stale threshold and fires the refetch", () => {
    const onCheckAgain = vi.fn();
    render(
      <CreateRunProgressBanner
        currentPhase="content"
        runStartedAt={new Date(
          Date.now() - EDITORIAL_RUN_CHECK_AGAIN_AFTER_MS - 1_000,
        ).toISOString()}
        runStage={EDITORIAL_RUN_STAGES.GENERATING}
        onCheckAgain={onCheckAgain}
      />,
    );
    expect(screen.getByText("stillRunningHint")).toBeInTheDocument();
    onCheckAgain.mockClear();
    fireEvent.click(screen.getByText("checkAgain"));
    expect(onCheckAgain).toHaveBeenCalledTimes(1);
  });

  it("renders without elapsed details when run_started_at is missing", () => {
    render(
      <CreateRunProgressBanner
        currentPhase="design"
        runStartedAt={null}
        runStage={null}
        onCheckAgain={() => undefined}
      />,
    );
    const banner = screen.getByTestId("run-progress-banner");
    expect(banner).toHaveTextContent('phaseAfter:{"phase":"design"}');
    expect(banner).not.toHaveTextContent("startedAt:");
    expect(screen.queryByText("checkAgain")).toBeNull();
  });

  it("ignores unknown stages instead of looking up a missing key", () => {
    render(
      <CreateRunProgressBanner
        currentPhase="content"
        runStartedAt={isoMinutesAgo(1)}
        runStage="brand_new_stage"
        onCheckAgain={() => undefined}
      />,
    );
    const banner = screen.getByTestId("run-progress-banner");
    expect(banner).not.toHaveTextContent("stage.brand_new_stage");
  });

  // Scenario: The screen says how many are ahead
  it("says how many are ahead instead of counting time", () => {
    render(
      <CreateRunProgressBanner
        currentPhase="outline"
        runningAction="approve"
        runStartedAt={isoMinutesAgo(30)}
        waitingAhead={2}
        onCheckAgain={() => undefined}
      />,
    );
    const banner = screen.getByTestId("run-waiting-banner");
    expect(banner).toHaveTextContent('waitingAhead:{"count":2}');
    expect(banner).not.toHaveTextContent("elapsed");
    expect(screen.queryByTestId("run-progress-banner")).toBeNull();
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("says that the next carousel waits, too", () => {
    render(
      <CreateRunProgressBanner
        currentPhase="outline"
        waitingAhead={0}
        onCheckAgain={() => undefined}
      />,
    );
    expect(screen.getByTestId("run-waiting-banner")).toHaveTextContent(
      'waitingAhead:{"count":0}',
    );
  });

  it("reads the state again while it shows, and stops when it goes away", () => {
    vi.useFakeTimers();
    const refresh = vi.fn();
    const { unmount } = render(
      <CreateRunProgressBanner
        currentPhase="outline"
        waitingAhead={1}
        onCheckAgain={refresh}
      />,
    );
    expect(refresh).toHaveBeenCalledTimes(1);
    vi.advanceTimersByTime(EDITORIAL_RUN_REFRESH_MS * 2);
    expect(refresh).toHaveBeenCalledTimes(3);
    unmount();
    vi.advanceTimersByTime(EDITORIAL_RUN_REFRESH_MS * 2);
    expect(refresh).toHaveBeenCalledTimes(3);
  });
});

import { fireEvent, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { DeploymentProvider } from "@/components/providers";
import type { CreateWorkflowApi } from "@/app/dashboard/create/workspace/create-workflow-panel-state";
import type { EditorialWorkflowState } from "@/modules/publishing";
import type { CarouselProjectResponse } from "@/schemas/carousel";
import { render } from "@/test/utils";
import { ReviewPage } from "./review-page";
import {
  approvedState,
  reviewProject,
  reviewState,
  routes,
  serve,
  type Sent,
} from "./review-page.test-utils";

vi.unmock("next-intl");
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
}));

afterEach(() => vi.unstubAllGlobals());

/** Approving on the review page (approve-opens-publishing-ae0811.feature). */
const APPROVE = "Approve carousel";
const REFUSED = "The carousel changed.";
const COLUMN = "What happens now";
const PUBLISHING = "Publish and download";
const DECISION = "Your decision";

interface Shown {
  state: EditorialWorkflowState;
  error: string | null;
  files: CarouselProjectResponse["files"];
  /** Whether the review is the tab that is open. */
  open: boolean;
}

interface Live {
  sent: Sent[];
  approve: ReturnType<typeof vi.fn>;
  change: (next: Partial<Shown>) => void;
}

const seen: Element[] = [];

/** The page as the workflow stands now. */
function Page({
  shown,
  approve,
}: Readonly<{
  shown: Shown;
  approve: Live["approve"];
}>): React.JSX.Element {
  const { state, error, files, open } = shown;
  const workflow = {
    state,
    loading: false,
    error,
    awaitingHumanReview: state.phase_status === "awaiting_human",
    refreshState: () => Promise.resolve(state),
    approve,
    revise: approve,
  } as unknown as CreateWorkflowApi;
  return (
    <DeploymentProvider personal>
      {open ? (
        <ReviewPage
          project={reviewProject({ files })}
          workflow={workflow}
          refetchProject={() => Promise.resolve()}
          failedCard={<p>failed card</p>}
        />
      ) : null}
    </DeploymentProvider>
  );
}

/** The page with a workflow that moves on when the test says so. */
function showLive(state: EditorialWorkflowState = reviewState()): Live {
  const sent = serve();
  const approve = vi.fn(() => Promise.resolve(state));
  let shown: Shown = { state, error: null, files: "ready", open: true };
  const { rerender } = render(<Page shown={shown} approve={approve} />);
  return {
    sent,
    approve,
    change: (next) => {
      shown = { ...shown, ...next };
      rerender(<Page shown={shown} approve={approve} />);
    },
  };
}

const working = () => reviewState({ phase_status: "in_progress" });

function pressApprove(): void {
  fireEvent.click(screen.getByRole("button", { name: APPROVE }));
}

beforeEach(() => {
  seen.length = 0;
  Element.prototype.scrollIntoView = function scrolled(this: Element) {
    seen.push(this);
  };
});

describe("After the approval", () => {
  // Scenario: The approval is being worked on
  it("shows who works on it, with the focus there", () => {
    const live = showLive();
    pressApprove();
    expect(seen).toHaveLength(0);

    live.change({ state: working() });

    const column = screen.getByRole("group", { name: COLUMN });
    expect(column).toHaveFocus();
    expect(seen).toEqual([column]);
  });

  // Scenario: The publish buttons come by themselves
  it("goes on to the publish buttons", async () => {
    const live = showLive();
    pressApprove();
    live.change({ state: working() });
    live.change({ state: approvedState() });

    const publishing = screen.getByRole("region", { name: PUBLISHING });
    expect(publishing).toHaveFocus();
    expect(seen.at(-1)).toBe(publishing);
    expect(
      await screen.findByRole("button", { name: "Publish now" }),
    ).toBeVisible();
    expect(screen.getByRole("button", { name: "Schedule" })).toBeVisible();
  });

  it("goes there when the approval is done before it was seen working", () => {
    const live = showLive();
    pressApprove();
    live.change({ state: approvedState() });

    expect(screen.getByRole("region", { name: PUBLISHING })).toHaveFocus();
  });

  // Scenario: The files are still being made
  it("waits for the files", () => {
    const live = showLive();
    pressApprove();
    live.change({ state: working() });
    live.change({ state: approvedState(), files: "making" });
    expect(screen.queryByRole("region", { name: PUBLISHING })).toBeNull();
    expect(screen.getByRole("group", { name: COLUMN })).toHaveFocus();

    live.change({ files: "ready" });
    expect(screen.getByRole("region", { name: PUBLISHING })).toHaveFocus();
  });

  // Scenario: The approval fails
  it("stays on the review and shows the error", () => {
    const live = showLive();
    live.approve.mockRejectedValueOnce(new Error(REFUSED));
    pressApprove();
    live.change({ error: REFUSED });

    const column = screen.getByRole("group", { name: COLUMN });
    expect(column).toHaveFocus();
    expect(column).toHaveTextContent(REFUSED);
    expect(screen.getByRole("region", { name: DECISION })).toBeVisible();

    seen.length = 0;
    live.change({ state: approvedState(), error: null });
    expect(seen).toHaveLength(0);
  });

  it("shows a run that broke", () => {
    const live = showLive();
    pressApprove();
    live.change({ state: reviewState({ phase_status: "failed" }) });

    expect(screen.getByRole("group", { name: COLUMN })).toHaveFocus();
    expect(screen.getByText("failed card")).toBeVisible();
  });

  // Scenario: The person went on to something else
  it("leaves somebody who looks at the slides where they are", () => {
    const live = showLive();
    pressApprove();
    live.change({ state: working() });
    const slide = screen.getByRole("button", { name: "Show slide 2" });
    slide.focus();
    seen.length = 0;

    live.change({ state: approvedState() });
    expect(slide).toHaveFocus();
    expect(seen).toHaveLength(0);
  });

  // Scenario: The person opened another tab
  it("does not move somebody who left and came back", () => {
    const live = showLive();
    pressApprove();
    live.change({ state: working() });
    seen.length = 0;
    live.change({ open: false });
    live.change({ state: approvedState() });
    live.change({ open: true });

    expect(screen.getByRole("region", { name: PUBLISHING })).not.toHaveFocus();
    expect(seen).toHaveLength(0);
  });

  // Scenario: Approving publishes nothing
  it("sends nothing to publish or schedule", () => {
    const live = showLive();
    pressApprove();
    live.change({ state: working() });
    live.change({ state: approvedState() });

    expect(live.approve).toHaveBeenCalledTimes(1);
    expect(routes(live.sent)).toEqual([]);
    expect(routes(live.sent, "PUT")).toEqual([]);
  });
});

// Scenario: An approved carousel is opened
it("does not move somebody who opens an approved carousel", () => {
  showLive(approvedState());

  expect(screen.getByRole("region", { name: PUBLISHING })).not.toHaveFocus();
  expect(seen).toHaveLength(0);
});

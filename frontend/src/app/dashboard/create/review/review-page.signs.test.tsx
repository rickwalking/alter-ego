/** Gherkin: tests/features/loading-signs-editor-ae0769.feature */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, fireEvent, screen, waitFor, within } from "@/test/utils";
import { slidesBeingMade } from "./readiness";
import {
  approvedState,
  LOW_SCORES,
  reviewState,
  serve,
  showPage,
} from "./review-page.test-utils";

vi.unmock("next-intl");
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
}));

const UPDATING = "Updating this slide";
const ASKED_MS = 5000;
const FAILED = 422;
const REPAIR = "/api/carousels/p1/repair";

const slides = (): HTMLElement =>
  screen.getByRole("region", { name: "Slides of the carousel" });
const spinners = (): number =>
  slides().querySelectorAll(".animate-spin").length;
const pulses = (): number => slides().querySelectorAll(".animate-pulse").length;
const large = (): HTMLElement =>
  screen.getByRole("img", { name: /, slide \d/ });
const button = (name: string | RegExp): HTMLElement =>
  screen.getByRole("button", { name });

/** Lets every request to `path` wait until it is released. */
function hold(path: string): () => void {
  const answer = vi.mocked(fetch).getMockImplementation();
  let release = (): void => undefined;
  const waits = new Promise<void>((done) => {
    release = done;
  });
  vi.mocked(fetch).mockImplementation(async (input, init) => {
    const address = input instanceof Request ? input.url : input.toString();
    if (address.includes(path)) {
      await waits;
    }
    return answer!(input, init);
  });
  return () => release();
}

beforeEach(() => {
  serve();
});
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("while the page opens", () => {
  // Scenario: The review page opens
  // Scenario: Less motion
  it("shows its shape until it is known how the carousel is", async () => {
    let known = (): void => undefined;
    const asked = new Promise<null>((done) => {
      known = () => done(null);
    });
    showPage({ state: null, workflow: { refreshState: () => asked } });
    const shape = screen.getByRole("status");
    expect(shape).toHaveTextContent("Opening the review");
    expect(shape).toHaveClass("motion-reduce:[&_.animate-pulse]:animate-none");
    await act(async () => {
      known();
      await asked;
    });
    expect(screen.queryByText("Opening the review")).toBeNull();
  });

  // Scenario: A finished slide is still downloading
  it("marks the place of a slide until it is there", async () => {
    showPage();
    const every = pulses();
    expect(every).toBe(4);
    fireEvent.load(large());
    await waitFor(() => expect(pulses()).toBe(every - 1));
  });

  // Scenario: The blog text is being read
  it("holds the place of the blog text", async () => {
    showPage();
    const release = hold("preview-blog");
    fireEvent.click(screen.getByRole("tab", { name: "Blog" }));
    const panel = screen.getByRole("tabpanel");
    expect(within(panel).getByRole("status")).toBeInTheDocument();
    expect(panel.querySelectorAll(".animate-pulse").length).toBeGreaterThan(1);
    release();
    await waitFor(() =>
      expect(panel.querySelectorAll(".animate-pulse")).toHaveLength(0),
    );
  });
});

describe("while the files are made", () => {
  // Scenario: The files are made while the review page is open
  it.each(["ready", "missing"] as const)(
    "marks every slide until the files are %s",
    async (files) => {
      vi.useFakeTimers({ shouldAdvanceTime: true });
      showPage({ project: { files: "making" }, reread: { files } });
      expect(screen.getByText(UPDATING)).toBeVisible();
      expect(large()).toBeInTheDocument();
      expect(spinners()).toBe(4);
      await act(() => vi.advanceTimersByTimeAsync(ASKED_MS));
      expect(screen.queryByText(UPDATING)).toBeNull();
      expect(spinners()).toBe(0);
    },
  );

  // Scenario: A finished slide is still downloading
  it("does not call a slide missing while it is being made", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    showPage({ project: { files: "making" }, reread: { files: "missing" } });
    fireEvent.error(large());
    expect(screen.queryByText("Slide not rendered yet")).toBeNull();
    await act(() => vi.advanceTimersByTimeAsync(ASKED_MS));
    expect(screen.getByText("Slide not rendered yet")).toBeVisible();
  });

  it("marks the slides while the last step runs without files", () => {
    showPage({
      state: reviewState({ phase_status: "in_progress" }),
      project: { files: null },
    });
    expect(screen.getByText(UPDATING)).toBeVisible();
  });

  it("marks nothing for files that are only owed", () => {
    showPage({ state: approvedState(), project: { files: "owed" } });
    expect(screen.queryByText(UPDATING)).toBeNull();
  });

  // Scenario: The files are made while the review page is open
  it("marks the slides a button has made again, until it failed", async () => {
    showPage({
      state: approvedState(),
      answers: {
        "POST /api/carousels/p1/republish": { status: FAILED, body: {} },
      },
    });
    const release = hold(REPAIR);
    fireEvent.click(button("Make files again"));
    await screen.findByText(UPDATING);
    const pressed = button("Making them again…");
    expect(pressed).toBeDisabled();
    expect(pressed).toHaveAttribute("aria-busy", "true");
    release();
    await screen.findByText(/Could not make the files again/);
    expect(screen.queryByText(UPDATING)).toBeNull();
  });

  // Scenario: Another cover is chosen
  it("marks the first slide alone for another cover", async () => {
    showPage({
      project: { content_mode: "pov" },
      answers: {
        "GET /api/carousels/p1/cover-options": {
          body: {
            project_id: "p1",
            current_asset_id: "a",
            options: [
              { asset_id: "a", source: "library" },
              { asset_id: "b", source: "library" },
            ],
          },
        },
      },
    });
    const release = hold("/workflow");
    fireEvent.click(button("Change cover"));
    const covers = await screen.findAllByRole("radio");
    fireEvent.click(covers[1]!);
    await screen.findByText(UPDATING);
    expect(spinners()).toBe(2);
    release();
    await waitFor(() => expect(screen.queryByText(UPDATING)).toBeNull());
  });

  it("knows which slides a request makes again", () => {
    const numbers = [1, 2, 3];
    const made = (all: boolean, cover: boolean): number[] => [
      ...slidesBeingMade(numbers, { all, cover }),
    ];
    expect(made(true, true)).toEqual(numbers);
    expect(made(false, true)).toEqual([1]);
    expect(made(false, false)).toEqual([]);
  });
});

describe("a decision on its way", () => {
  const busy = (name: string): boolean =>
    button(new RegExp(name)).getAttribute("aria-busy") === "true";

  // Scenario: One decision is on its way
  it("shows on the button that was pressed and closes the others", () => {
    showPage({
      state: reviewState({
        rubric_scores: { ...LOW_SCORES, review_rounds: 2 },
      }),
      workflow: { loading: true },
    });
    expect(busy("Approve carousel")).toBe(true);
    const wish = screen.getByLabelText("Ask for changes");
    fireEvent.submit(wish.closest("form")!);
    expect(busy("Send request")).toBe(true);
    expect(busy("Approve carousel")).toBe(false);
    expect(button("Approve carousel")).toBeDisabled();
  });
});

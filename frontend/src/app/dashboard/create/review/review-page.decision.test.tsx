/** Gherkin: tests/features/review-publish-page-ae0749.feature */
import { afterEach, describe, expect, it, vi } from "vitest";
import { fireEvent, screen, waitFor } from "@/test/utils";
import {
  approvedState,
  LOW_SCORES,
  reviewState,
  routes,
  showPage,
} from "./review-page.test-utils";

vi.unmock("next-intl");
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
}));

afterEach(() => vi.unstubAllGlobals());

const APPROVE = "Approve carousel";
const SEND = "Send request";

function button(name: string | RegExp): HTMLElement {
  return screen.getByRole("button", { name });
}

function blocking(message: string) {
  return {
    validation_status: "invalid",
    validated_at: "2026-12-27T00:00:00Z",
    blocking: true,
    violations: [
      { code: "some_new_rule", message, slide_index: 1, locale: "pt" },
    ],
  };
}

describe("the approval", () => {
  // Scenario: The names of the team do not load
  it("says the review is done when nobody's name is known", async () => {
    const { sent } = showPage({
      answers: { "GET /api/studio-team": { status: 500 } },
    });
    await waitFor(() => expect(sent.length).toBeGreaterThan(0));
    expect(screen.getByRole("heading", { name: "Review done" })).toBeVisible();
  });

  // Scenario: Approving does not publish
  it("sends the approval once and calls no channel", async () => {
    const { approve, sent } = showPage();
    expect(screen.getByText(/Approving publishes nothing/)).toBeVisible();
    expect(screen.queryByText("Publish now")).toBeNull();
    fireEvent.click(button(APPROVE));
    expect(approve).toHaveBeenCalledTimes(1);
    await waitFor(() => expect(sent.length).toBeGreaterThan(0));
    expect(routes(sent)).toEqual([]);
  });

  // Scenario: A blocked text closes the approval
  it("is closed while a point blocks it, and says why", () => {
    const state = reviewState({
      presentation_validation: blocking("Title is empty"),
    });
    showPage({ state });
    expect(button(APPROVE)).toBeDisabled();
    expect(screen.getByText(/opens once the points in red/)).toBeVisible();
    expect(screen.getByText("1 point holds the approval")).toBeVisible();
    expect(screen.getByText(/Title is empty/)).toHaveClass("text-neon-red");
  });

  // Scenario: A company's low score holds the approval
  // Scenario: A low score is named with its slides
  it("tells a company that its score holds it, and stays possible", () => {
    const { approve } = showPage({
      state: reviewState({ rubric_scores: LOW_SCORES }),
      company: { publishes: false },
    });
    expect(screen.getByText("1 point holds the approval")).toBeVisible();
    expect(
      screen.getByText("Voz: 58 out of 100, minimum 70. Frases longas."),
    ).toHaveClass("text-neon-red");
    expect(screen.getByText(/gets new scores before/)).toBeVisible();
    fireEvent.click(button(APPROVE));
    expect(approve).toHaveBeenCalledTimes(1);
  });

  // Scenario: A carousel that could not be scored says so
  it("tells a company that the scoring failed", () => {
    showPage({
      state: reviewState({ rubric_scores: { not_scored: true } }),
      company: { publishes: false },
    });
    expect(screen.getByText(/could not be scored/)).toBeVisible();
    expect(button(APPROVE)).toBeEnabled();
  });

  // Scenario: A person approves below the minimum with a reason
  it("takes a written reason after two failed reviews", () => {
    const { approve } = showPage({
      state: reviewState({
        rubric_scores: { ...LOW_SCORES, person_may_approve: true },
      }),
      company: { publishes: false },
    });
    fireEvent.change(screen.getByLabelText("Why is this carousel ready?"), {
      target: { value: "The broker checked it." },
    });
    fireEvent.click(button("Approve with this reason"));
    expect(approve).toHaveBeenCalledExactlyOnceWith({
      approvalReason: "The broker checked it.",
    });
  });

  // Scenario: The reason is shown with the scores
  it("shows the reason once it is approved", () => {
    const rubric_scores = {
      ...LOW_SCORES,
      approved_with: { reason: "The broker checked it." },
    };
    showPage({ state: approvedState({ rubric_scores }) });
    expect(
      screen.getByText(
        "Approved below the minimum by a person: The broker checked it.",
      ),
    ).toBeVisible();
  });
});

describe("asking for changes", () => {
  // Scenario: Asking for changes sends the words and the step
  it("sends the words and the chosen step", async () => {
    const { revise } = showPage();
    const wish = screen.getByLabelText("Ask for changes");
    fireEvent.click(button(SEND));
    expect(screen.getByRole("alert")).toHaveTextContent(/\w/);
    expect(revise).not.toHaveBeenCalled();

    fireEvent.change(wish, { target: { value: "A simpler title" } });
    expect(screen.queryByRole("alert")).toBeNull();
    fireEvent.change(screen.getByLabelText("Go back to"), {
      target: { value: "outline" },
    });
    fireEvent.click(button(SEND));
    expect(revise).toHaveBeenCalledExactlyOnceWith("A simpler title", {
      targetPhase: "outline",
    });
    await waitFor(() => expect(wish).toHaveValue(""));
  });
});

describe("when there is nothing to decide", () => {
  // Scenario: The run failed
  it("shows what failed and how to try again", () => {
    showPage({ state: reviewState({ phase_status: "failed" }) });
    expect(screen.getByText("failed card")).toBeVisible();
    expect(screen.queryByRole("button", { name: APPROVE })).toBeNull();
  });

  // Scenario: A step is running
  it("shows who works on it and offers no decision", () => {
    showPage({ state: reviewState({ phase_status: "in_progress" }) });
    expect(screen.getByTestId("run-progress-banner")).toBeVisible();
    expect(screen.queryByRole("button", { name: APPROVE })).toBeNull();
    expect(screen.queryByRole("button", { name: SEND })).toBeNull();
  });
});

const VERSION = {
  version_number: 3,
  field: "caption",
  text: "Uma legenda antiga",
  author_id: null,
  author_name: "Ana",
  created_at: "2026-12-26T00:00:00Z",
};

describe("the texts", () => {
  function edit(text: string): void {
    fireEvent.click(button("Edit caption"));
    fireEvent.change(screen.getByLabelText("Instagram caption (PT)"), {
      target: { value: text },
    });
  }

  // Scenario: The texts are read only until they are edited
  it("reads as text, and is edited and saved on request", async () => {
    const { sent } = showPage({
      answers: {
        "PATCH /api/carousels/p1/copy": {
          body: {
            project_id: "p1",
            caption: "Nova",
            linkedin_post_pt: null,
            linkedin_post_en: null,
            lock_version: 5,
          },
        },
      },
      reread: { caption: "Nova" },
    });
    expect(screen.getByText("Uma legenda #ia")).toBeVisible();
    expect(screen.getByText("15 of 2,200 characters")).toBeVisible();
    expect(screen.getByText(/^1 of \d+ hashtags$/)).toBeVisible();
    expect(screen.queryByRole("textbox", { name: /caption/ })).toBeNull();

    edit("Nova");
    fireEvent.click(button("Save"));
    await waitFor(() => expect(button("Edit caption")).toBeVisible());
    expect(screen.getByText("Nova")).toBeVisible();
    expect(sent).toContainEqual({
      route: "PATCH /api/carousels/p1/copy",
      body: { caption: "Nova" },
    });
  });

  it("drops an edit on request", () => {
    showPage();
    edit("Outra");
    fireEvent.click(button("Discard edit"));
    expect(screen.getByText("Uma legenda #ia")).toBeVisible();
    expect(button(APPROVE)).toBeEnabled();
  });

  // Scenario: Unsaved texts wait
  // Scenario: Approve and send back wait for unsaved or saving texts
  it("holds the decision while a text is not saved", () => {
    showPage();
    edit("Outra");
    expect(button(APPROVE)).toBeDisabled();
    expect(button(SEND)).toBeDisabled();
    expect(button("Copy")).toBeDisabled();
    expect(screen.getByText(/Save or discard the edited text/)).toBeVisible();
  });

  // Scenario: The checkpoint text is shown when the project has none
  // Scenario: The final review shows the saved project text
  it.each([
    [null, "From the workflow"],
    ["Saved by a person", "Saved by a person"],
  ])("shows the saved text %j, else the workflow's", (caption, shown) => {
    showPage({
      state: reviewState({ caption: "From the workflow" }),
      project: { caption },
    });
    expect(screen.getByText(shown)).toBeVisible();
  });

  // Scenario: Switching tabs keeps unsaved drafts
  it("keeps an edit while another text is open", () => {
    showPage();
    edit("Outra");
    fireEvent.click(screen.getByRole("tab", { name: "LinkedIn" }));
    expect(screen.getByText("Texto em português")).toBeVisible();
    fireEvent.click(screen.getByRole("tab", { name: "Caption" }));
    expect(screen.getByLabelText("Instagram caption (PT)")).toHaveValue(
      "Outra",
    );
  });

  // Scenario: A stale save explains itself and refetches
  // Scenario: A save refused for another reason explains why
  it.each([
    ["version_conflict", /changed since the page opened/],
    ["caption_published", /already published on Instagram/],
  ])("keeps the edit when the save is refused: %s", async (detail, why) => {
    showPage({
      answers: {
        "PATCH /api/carousels/p1/copy": { status: 409, body: { detail } },
      },
    });
    edit("Outra");
    fireEvent.click(button("Save"));
    expect(await screen.findByText(why)).toBeVisible();
    expect(screen.getByLabelText("Instagram caption (PT)")).toHaveValue(
      "Outra",
    );
    expect(button(APPROVE)).toBeDisabled();
  });

  // Scenario: Leaving the review with unsaved edits asks first
  // Scenario: Unsaved texts wait
  it("holds every channel and asks before the page is left", () => {
    showPage({ state: approvedState() });
    edit("Outra");
    for (const name of [
      "Publish now",
      "Publish on the site",
      "Write blog post",
      "Copy the text (PT)",
    ]) {
      expect(button(name)).toBeDisabled();
    }
    fireEvent.click(screen.getByRole("link", { name: "Open in the editor" }));
    expect(screen.getByRole("dialog")).toBeVisible();
    fireEvent.click(button("Keep editing"));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(screen.getByLabelText("Instagram caption (PT)")).toHaveValue(
      "Outra",
    );
  });

  // Scenario: Earlier versions are next to the text
  it("shows the earlier versions next to the text", async () => {
    showPage({
      answers: {
        "GET /api/carousels/p1/copy/versions": {
          body: { project_id: "p1", versions: [VERSION], next_before: null },
        },
      },
    });
    fireEvent.click(
      await screen.findByRole("button", { name: "Earlier versions (1)" }),
    );
    expect(button(/^Restore/)).toBeVisible();
    fireEvent.click(button("Hide versions"));
    expect(screen.queryByRole("button", { name: /^Restore/ })).toBeNull();
  });
});

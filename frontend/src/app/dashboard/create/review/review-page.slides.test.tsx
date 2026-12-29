/** Gherkin: tests/features/review-publish-page-ae0749.feature */
import { afterEach, describe, expect, it, vi } from "vitest";
import { fireEvent, screen, waitFor, within } from "@/test/utils";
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

window.HTMLElement.prototype.scrollIntoView = vi.fn();

afterEach(() => vi.unstubAllGlobals());

function large(): HTMLImageElement {
  return screen.getByRole<HTMLImageElement>("img", { name: /, slide \d/ });
}

describe("the slides of the review page", () => {
  // Scenario: The slides show one large and the others as thumbnails
  it("shows one large and lets a person walk through the others", () => {
    showPage();
    expect(large().src).toContain("slide_1.jpg?lang=pt");
    expect(screen.getByText("Slide 1 of 3")).toBeVisible();
    expect(screen.queryByRole("button", { name: "Previous slide" })).toBeNull();

    fireEvent.click(screen.getByRole("button", { name: "Show slide 3" }));
    expect(large().src).toContain("slide_3.jpg");
    expect(
      screen.getByRole("button", { name: "Show slide 3" }),
    ).toHaveAttribute("aria-current", "true");
    expect(screen.queryByRole("button", { name: "Next slide" })).toBeNull();

    fireEvent.click(screen.getByRole("button", { name: "Previous slide" }));
    expect(screen.getByText("Slide 2 of 3")).toBeVisible();
  });

  // Scenario: Thumbnails are small and the large slide is whole
  it("asks for small copies in the thumbnails only", () => {
    showPage();
    const thumb = screen
      .getByRole("button", { name: "Show slide 1" })
      .querySelector("img");
    expect(thumb?.src).toContain("slide_1.jpg?lang=pt");
    expect(thumb?.src).toMatch(/&w=264$/);
    expect(large().src).not.toContain("w=");
  });

  // Scenario: The language switch changes the slides and the LinkedIn post
  it("changes the slides, the PDF and the post with the language", () => {
    showPage({ state: approvedState() });
    fireEvent.click(screen.getByRole("tab", { name: "LinkedIn" }));
    expect(screen.getByText("Texto em português")).toBeVisible();

    fireEvent.click(screen.getByRole("button", { name: "en" }));
    expect(large().src).toContain("lang=en");
    expect(large()).toHaveAccessibleName("AI agents, slide 1");
    expect(screen.getByText("Text in English")).toBeVisible();
    expect(
      screen.getByRole("link", { name: "Download the PDF (EN)" }),
    ).toHaveAttribute("href", expect.stringContaining("lang=en"));

    fireEvent.click(screen.getByRole("tab", { name: "Caption" }));
    expect(
      screen.getByText(/caption is published in Portuguese only/),
    ).toBeVisible();
  });

  // Scenario: A slide that is not drawn yet says so
  it("says that a slide is not drawn yet", () => {
    showPage();
    fireEvent.error(large());
    expect(screen.getByText("Slide not rendered yet")).toBeVisible();
  });

  // Scenario: The slides open in the editor
  it("leads to the editor of the carousel", () => {
    showPage();
    expect(
      screen.getByRole("link", { name: "Open in the editor" }),
    ).toHaveAttribute("href", "/dashboard/create/p1/editor");
  });

  it("offers another cover only where the carousel has them", () => {
    showPage();
    expect(screen.queryByRole("button", { name: "Change cover" })).toBeNull();
  });
});

const WARNING = {
  validation_status: "valid",
  validated_at: "2026-12-27T00:00:00Z",
  blocking: false,
  violations: [
    {
      code: "some_new_rule",
      message: "Two ideas on one slide",
      severity: "warning" as const,
      slide_index: 2,
      locale: "pt",
      field: "body",
    },
  ],
};

describe("what the reviewer found", () => {
  // Scenario: What the reviewer found leads to its slide
  it("leads from the point to its slide", async () => {
    showPage({ state: reviewState({ presentation_validation: WARNING }) });
    expect(await screen.findByText("Clareza reviewed it")).toBeVisible();
    expect(screen.getByText("1 point for you to look at")).toBeVisible();
    const found = screen.getByRole("region", { name: "What the review found" });
    expect(
      within(found).getByText(
        "Main text in Portuguese: Two ideas on one slide",
      ),
    ).toBeVisible();
    expect(
      screen.getByRole("button", {
        name: "Show slide 2, it has a point to look at",
      }),
    ).toBeVisible();

    fireEvent.click(
      within(found).getByRole("button", { name: "Show slide 2" }),
    );
    expect(screen.getByText("Slide 2 of 3")).toBeVisible();
  });

  // Scenario: A law without a source is explained in the reader's language
  it("explains a law that has no source", () => {
    const violations = [
      {
        code: "claim_law_unsourced",
        message: "raw backend words",
        severity: "warning" as const,
        slide_index: 3,
      },
    ];
    showPage({
      state: reviewState({
        presentation_validation: { ...WARNING, violations },
      }),
    });
    expect(screen.getByText(/source/)).toBeVisible();
    expect(screen.queryByText("raw backend words")).toBeNull();
  });

  // Scenario: Nothing to look at
  it("says so when there is nothing to look at", () => {
    showPage();
    expect(screen.getByText("Nothing to look at.")).toBeVisible();
    // Scenario: The scores are listed when there are any
    expect(screen.queryByRole("region", { name: "Scores" })).toBeNull();
  });

  // Scenario: The scores are listed when there are any
  // Scenario: The personal studio has no hold
  it("lists the scores with the low one in red", () => {
    showPage({ state: reviewState({ rubric_scores: LOW_SCORES }) });
    const scores = screen.getByRole("region", { name: "Scores" });
    expect(within(scores).getByText("58")).toHaveClass("text-neon-red");
    expect(within(scores).getByText("82")).not.toHaveClass("text-neon-red");
    expect(within(scores).getByText("Frases longas.")).toBeInTheDocument();
    expect(screen.getByText("1 point for you to look at")).toBeVisible();
  });

  it("lists the plain numbers of a carousel without a rubric", () => {
    showPage({ state: reviewState({ rubric_scores: { voice_match: 81 } }) });
    const scores = screen.getByRole("region", { name: "Scores" });
    expect(within(scores).getByText("voice match")).toBeVisible();
    expect(within(scores).getByText("81")).toBeVisible();
  });
});

describe("a carousel without a workflow", () => {
  it("asks once, then offers its files and channels", async () => {
    const { sent } = showPage({
      state: null,
      project: { design_tokens: { images: { slides: ["slide_1.jpg"] } } },
    });
    expect(await screen.findByText("Ready")).toBeVisible();
    expect(
      screen.queryByRole("link", { name: "Open in the editor" }),
    ).toBeNull();
    expect(screen.queryByRole("button", { name: "Publish now" })).toBeNull();
    await waitFor(() => expect(routes(sent)).toEqual([]));
  });
});

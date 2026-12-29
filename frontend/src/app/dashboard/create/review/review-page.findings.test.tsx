/** Gherkin: tests/features/final-review-findings-ae0783.feature */
import { afterEach, describe, expect, it, vi } from "vitest";
import { fireEvent, screen, within } from "@/test/utils";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import type {
  EditorialWorkflowState,
  SlideValidationViolation,
} from "@/modules/publishing";
import { reviewState, showPage } from "./review-page.test-utils";
import { REVIEW_CHECKS } from "./final-review";

vi.unmock("next-intl");
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
}));

window.HTMLElement.prototype.scrollIntoView = vi.fn();

const NOTHING = "Nothing to look at.";
const NEW_CODES = [
  "language_mixed",
  "portuguese_missing",
  "too_many_points",
  "picture_blank",
  "sources_without_details",
  "closing_other_person",
] as const;

function point(
  code: string,
  slide: number | null,
  place: Partial<SlideValidationViolation> = {},
): SlideValidationViolation {
  return {
    code,
    message: "raw backend words",
    severity: "warning",
    slide_index: slide,
    ...place,
  };
}

function reviewed(
  points: SlideValidationViolation[],
  not_checked: string[] = [],
): EditorialWorkflowState {
  return reviewState({ final_review: { points, not_checked } });
}

function found(): HTMLElement {
  return screen.getByRole("region", { name: "What the review found" });
}

afterEach(() => vi.unstubAllGlobals());

describe("what the reviewer found on the finished carousel", () => {
  // Scenario: The faults are named with the way to their slide
  it("names each fault and leads to its slide", () => {
    showPage({
      state: reviewed([
        point("picture_blank", 2),
        point("copy_truncated", 3, {
          locale: "pt",
          field: "summary_points[1].title",
        }),
      ]),
    });
    expect(within(found()).getByText("The picture is empty.")).toBeVisible();
    expect(
      within(found()).getByText(
        "Title of item 2 in Portuguese: The text looks cut off; finish the sentence",
      ),
    ).toBeVisible();
    expect(
      within(found()).getByText("2 points for you to look at"),
    ).toBeVisible();
    fireEvent.click(
      within(found()).getByRole("button", { name: "Show slide 3" }),
    );
    expect(screen.getByText("Slide 3 of 3")).toBeVisible();
  });

  // Scenario: The faults are named with the way to their slide
  it.each([
    ["summary_points", "List of items in Portuguese: "],
    ["closing_line", "Closing text in Portuguese: "],
    ["added[0].title", "Added text 1 in Portuguese: "],
    ["features[0].body", "Text of item 1 in Portuguese: "],
    ["unheard_of", "Text in Portuguese: "],
  ])("names the text %s in words", (field, label) => {
    showPage({
      state: reviewed([point("some_new_rule", 2, { locale: "pt", field })]),
    });
    expect(
      within(found()).getByText(`${label}raw backend words`),
    ).toBeVisible();
  });

  // Scenario: The same fault on several slides is one line
  it("lists the same fault of several slides once, with each slide", () => {
    showPage({
      state: reviewed([
        point("picture_blank", 3),
        point("picture_blank", 1),
        point("copy_truncated", 2, { locale: "pt", field: "body" }),
        point("picture_blank", 2),
      ]),
    });
    expect(screen.getByText("2 points for you to look at")).toBeVisible();
    const lines = within(found()).getAllByRole("listitem");
    expect(lines).toHaveLength(2);
    const pictures = within(found()).getByText(
      "The picture is empty.",
    ).parentElement!;
    expect(within(pictures).getAllByRole("button")).toHaveLength(3);
    fireEvent.click(
      within(pictures).getByRole("button", { name: "Show slide 3" }),
    );
    expect(screen.getByText("Slide 3 of 3")).toBeVisible();
  });

  // Scenario: A missing text is told in plain words
  it.each([
    ["translation_missing", "body", "The main text in English is missing"],
    ["portuguese_missing", "heading", "The title in Portuguese is missing"],
    ["translation_missing", null, "The text in English is missing"],
  ])("tells %s of %s in plain words", (code, field, sentence) => {
    showPage({ state: reviewed([point(code, 2, { field })]) });
    expect(within(found()).getByText(sentence)).toBeVisible();
  });

  // Scenario: A missing text is told in plain words
  it("names the language the finding says, once for two checks", () => {
    const place = { field: "body", locale: "pt" };
    showPage({
      state: reviewed([
        point("translation_missing", 2, place),
        point("portuguese_missing", 2, place),
      ]),
    });
    expect(
      within(found()).getByText("The main text in Portuguese is missing"),
    ).toBeVisible();
    expect(within(found()).getAllByRole("listitem")).toHaveLength(1);
  });

  // Scenario: A fault two checks found is listed once
  it("lists a fault of two checks once", () => {
    const same = point("wrong_language", 2, { locale: "pt", field: "heading" });
    const state = reviewed([same]);
    showPage({
      state: {
        ...state,
        presentation_validation: {
          validation_status: "valid",
          validated_at: "2026-12-27T00:00:00Z",
          blocking: false,
          violations: [same],
        },
      },
    });
    expect(within(found()).getAllByRole("listitem")).toHaveLength(1);
  });

  // Scenario: Nothing was found and every check ran
  it("says that there is nothing only after every check ran", () => {
    showPage({ state: reviewed([]) });
    expect(screen.getByText(NOTHING)).toBeVisible();
    expect(screen.queryByRole("button", { name: "Check again" })).toBeNull();
  });

  // Scenario: A check could not run
  it("says which check could not run", () => {
    const refreshState = vi.fn(() => Promise.resolve(null));
    showPage({
      state: reviewed([], ["pictures", "scores"]),
      workflow: { refreshState },
    });
    expect(screen.queryByText(NOTHING)).toBeNull();
    expect(
      screen.getByText("Nothing found in what could be checked."),
    ).toBeVisible();
    expect(
      within(found()).getByText("I could not check: the pictures, the scores."),
    ).toBeVisible();
    expect(refreshState).not.toHaveBeenCalled();
    fireEvent.click(
      within(found()).getByRole("button", { name: "Check again" }),
    );
    expect(refreshState).toHaveBeenCalledOnce();
  });

  // Scenario: Points and a check that could not run
  it("shows the points beside the check that could not run", () => {
    showPage({ state: reviewed([point("picture_blank", 2)], ["sources"]) });
    expect(screen.getByText("1 point for you to look at")).toBeVisible();
    expect(
      within(found()).getByText("I could not check: the sources."),
    ).toBeVisible();
  });

  // Scenario: The review did not come with the state
  it("says that it is checking while the review is not there", () => {
    const refreshState = vi.fn(() => new Promise<null>(() => undefined));
    showPage({
      state: reviewState({ final_review: null }),
      workflow: { refreshState },
    });
    expect(screen.getByText("Checking the slides…")).toBeVisible();
    expect(screen.queryByText(NOTHING)).toBeNull();
    expect(refreshState).toHaveBeenCalledOnce();
  });

  // Scenario: The review does not come at all
  it.each([
    ["answers without it", () => Promise.resolve(null)],
    ["fails", () => Promise.reject(new Error("offline"))],
  ])("says that it could not check when the server %s", async (_, answer) => {
    const refreshState = vi.fn(answer);
    showPage({
      state: reviewState({ final_review: null }),
      workflow: { refreshState },
    });
    expect(
      await screen.findByText("The carousel could not be checked."),
    ).toBeVisible();
    expect(screen.queryByText(NOTHING)).toBeNull();
    expect(refreshState).toHaveBeenCalledOnce();
    expect(
      within(found()).getByRole("button", { name: "Check again" }),
    ).toBeVisible();
  });

  // Scenario: A step is running
  it("waits for the step that runs", () => {
    showPage({
      state: reviewState({
        phase_status: "in_progress",
        final_review: null,
      }),
    });
    expect(
      screen.getByText("The check comes when this step is done."),
    ).toBeVisible();
    expect(screen.queryByText(NOTHING)).toBeNull();
  });

  // Scenario: Points of an earlier step without the review
  it("shows the stored points and that the carousel was not checked", async () => {
    const violations = [point("copy_truncated", 2)];
    showPage({
      state: reviewState({
        final_review: null,
        presentation_validation: {
          validation_status: "valid",
          validated_at: "2026-12-27T00:00:00Z",
          blocking: false,
          violations,
        },
      }),
    });
    expect(
      await within(found()).findByText("The carousel could not be checked."),
    ).toBeVisible();
    expect(screen.getByText("1 point for you to look at")).toBeVisible();
  });

  // Scenario: Every fault is told in Portuguese and in English
  it.each([
    ["en", en],
    ["pt", pt],
  ])("has every text in %s", (_, texts) => {
    const { codes } = texts.editorialWorkflow.review.fieldErrors;
    const { checks } = texts.reviewPage.findings;
    expect(NEW_CODES.map((code) => codes[code]).every(Boolean)).toBe(true);
    expect(new Set(Object.keys(checks))).toEqual(new Set(REVIEW_CHECKS));
  });
});

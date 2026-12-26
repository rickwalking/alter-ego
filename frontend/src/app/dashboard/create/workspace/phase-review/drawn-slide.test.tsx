import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import type { EditorialWorkflowState } from "@/modules/editorial";
import { ContentPhaseReview } from "./content-phase-review";

/**
 * Gherkin: tests/features/review-as-drawn-ae0706.feature and
 * tests/features/review-labels-ae0715.feature.
 */

const SENTENCE = "Siga a Mercado Aurora para a próxima.";
const ENGLISH = "Follow Mercado Aurora for the next one.";
const COPY = "Confira a indicação";
const SOURCE = "Lei 15.040/2024, art. 113";

function slide(index: number, type: string, heading: string) {
  return {
    slide_index: index,
    slide_type: type,
    presentation_pt: { heading, body: "" },
    presentation_en: { heading: `${heading} (en)`, body: "" },
  };
}

const STATE = {
  project_id: "p1",
  current_phase: "content",
  phase_status: "awaiting_human",
  slide_drafts: [],
  localized_slides: [slide(2, "summary", "Quem recebe"), slide(8, "cta", COPY)],
  drawn_slides: [
    { slide_index: 2, sentence_pt: "", sentence_en: "", source: SOURCE },
    {
      slide_index: 8,
      sentence_pt: SENTENCE,
      sentence_en: ENGLISH,
      source: "",
    },
  ],
} as unknown as EditorialWorkflowState;

describe("the review of a company's slides", () => {
  /** Scenario: The last slide shows the sentence that is drawn */
  it("shows the drawn sentence instead of the stored copy", () => {
    render(<ContentPhaseReview state={STATE} />);
    expect(screen.getByText(SENTENCE)).toHaveAttribute("lang", "pt-BR");
    expect(screen.getByText(ENGLISH)).toHaveAttribute("lang", "en");
    expect(screen.queryByText(COPY)).toBeNull();
    expect(screen.getByText("Quem recebe")).toBeInTheDocument();
    expect(
      screen.getByText("This is the sentence on the slide."),
    ).toBeInTheDocument();
  });

  /** Scenario: An editable last slide says that its fields are not drawn */
  it("keeps the fields where they can be edited", () => {
    render(
      <ContentPhaseReview state={STATE} editable onSlidesChange={vi.fn()} />,
    );
    expect(screen.getByText(SENTENCE)).toBeInTheDocument();
    expect(screen.getByDisplayValue(COPY)).toBeInTheDocument();
    expect(
      screen.getAllByText(/The fields below do not appear on it/),
    ).toHaveLength(1);
  });

  /** Scenario: A slide shows the source in its footer */
  it("shows the source of the slide that names one", () => {
    render(<ContentPhaseReview state={STATE} />);
    expect(screen.getAllByText(/Source in the slide footer/)).toHaveLength(1);
    expect(
      screen.getByText(`Source in the slide footer: ${SOURCE}`),
    ).toBeInTheDocument();
  });

  /** Scenario: A law without a source is explained in the reader's language */
  it("explains a law without a source", () => {
    const warned = {
      ...STATE,
      presentation_validation: {
        validation_status: "valid",
        validated_at: "2026-12-26T00:00:00Z",
        blocking: false,
        violations: [
          {
            code: "claim_law_unsourced",
            message: "raw",
            slide_index: 2,
            locale: "pt",
            severity: "warning",
          },
        ],
      },
    } as unknown as EditorialWorkflowState;
    render(<ContentPhaseReview state={warned} />);
    expect(screen.getByText(/shows no source/)).toBeInTheDocument();
    expect(screen.queryByText(/raw/)).toBeNull();
  });

  /** Scenario: A slide shows the handwritten labels of its drawing */
  it("lists the handwritten labels in both languages", () => {
    const labelled = {
      ...STATE,
      drawn_slides: [
        {
          slide_index: 2,
          sentence_pt: "",
          sentence_en: "",
          source: "",
          labels_pt: ["Bia", "Rodrigo"],
          labels_en: ["Bea", "Rod"],
        },
      ],
    };
    render(<ContentPhaseReview state={labelled} />);
    expect(screen.getByText("Bia · Rodrigo")).toHaveAttribute("lang", "pt-BR");
    expect(screen.getByText("Bea · Rod")).toHaveAttribute("lang", "en");
    expect(screen.getAllByText(/Handwritten in the drawing/)).toHaveLength(2);
  });

  /** Scenario: A drawing without labels adds nothing */
  it("does not mention labels when the drawing has none", () => {
    render(<ContentPhaseReview state={STATE} />);
    expect(screen.queryByText(/Handwritten in the drawing/)).toBeNull();
  });

  /** Scenario: A carousel that draws only its copy is reviewed as before */
  it("adds nothing without drawn parts", () => {
    render(
      <ContentPhaseReview state={{ ...STATE, drawn_slides: undefined }} />,
    );
    expect(screen.getByText(COPY)).toBeInTheDocument();
    expect(screen.queryByText(/on the slide/)).toBeNull();
    expect(screen.queryByText(/slide footer/)).toBeNull();
  });
});

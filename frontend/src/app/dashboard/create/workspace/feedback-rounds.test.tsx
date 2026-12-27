/** Gherkin: tests/features/feedback-rounds-ae0745.feature */
import { fireEvent, screen } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import { describe, expect, it, vi } from "vitest";
import pt from "@/i18n/locales/pt.json";
import { render } from "@/test/utils";
import type { EditorialWorkflowState, RoundAnswer } from "@/modules/editorial";
import { CreatePhaseReview } from "./create-phase-review";

vi.unmock("next-intl");
vi.mock("@/modules/studio-team", () => ({
  AgentFace: () => null,
  useAgentName: () => (role: string) => (role === "story" ? "Tomás" : "Zaya"),
}));

const ANSWER: RoundAnswer = {
  outcome: "changed",
  said: "",
  slides: [],
  added: 0,
  removed: 0,
};

function show(
  phase: "research" | "outline",
  answer?: Partial<RoundAnswer>,
  onRemoveSource?: (position: number) => void,
): void {
  const state = {
    project_id: "p",
    current_phase: phase,
    outline: [{ slide_index: 1, title: "Abertura" }],
    research_findings: [
      { source: "Lei", key_points: ["um"], from_studio: true },
      { source: "Página", key_points: ["dois"] },
    ],
    ...(answer && { round_answers: { [phase]: { ...ANSWER, ...answer } } }),
  } as unknown as EditorialWorkflowState;
  render(
    <NextIntlClientProvider locale="pt" messages={pt}>
      <CreatePhaseReview
        projectId="p"
        state={state}
        onRemoveSource={onRemoveSource}
      />
    </NextIntlClientProvider>,
  );
}

describe("what the agent did with the feedback", () => {
  // Scenario: The agent of the step says what changed
  it("is told in their words, with the slides that changed", () => {
    show("outline", { said: "Corrigi a data.", slides: [2, 5] });
    expect(screen.getByText("Tomás")).toBeInTheDocument();
    expect(screen.getByText("Corrigi a data.")).toBeInTheDocument();
    expect(screen.getByTestId("run-facts")).toHaveTextContent(
      "Mudaram os slides 2, 5",
    );
  });

  // Scenario: Without words of their own a plain line is shown
  it.each(["changed", "partly", "unchanged", "question", "off_topic"] as const)(
    "has a plain line for %s",
    (outcome) => {
      show("research", { outcome, added: 1, removed: 2 });
      expect(
        screen.getByText(pt.create.roundAnswer.research[outcome]),
      ).toBeInTheDocument();
      expect(screen.getByTestId("run-facts")).toHaveTextContent(
        "1 fonte nova · 2 fontes tiradas",
      );
    },
  );

  // Scenario: No feedback, no answer
  it("is not there when nobody gave feedback", () => {
    show("research");
    expect(screen.queryByTestId("round-answer")).not.toBeInTheDocument();
    expect(screen.getByText("Página")).toBeInTheDocument();
  });
});

describe("taking a source out", () => {
  // Scenario: A source is taken out on the page
  // Scenario: The studio's own source has no button
  it("offers it for every source but the studio's own", () => {
    const remove = vi.fn();
    show("research", undefined, remove);
    expect(screen.queryByLabelText("Tirar a fonte Lei")).toBeNull();
    fireEvent.click(screen.getByLabelText("Tirar a fonte Página"));
    expect(remove).toHaveBeenCalledWith(2);
  });

  // Scenario: Nothing can be taken out while a run is going
  it("is closed when the step takes no decision", () => {
    show("research");
    expect(screen.queryByText("Tirar")).toBeNull();
  });
});

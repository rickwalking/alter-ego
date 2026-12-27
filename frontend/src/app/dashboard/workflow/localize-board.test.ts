import { describe, expect, it } from "vitest";
import type { KanbanColumn } from "@/schemas/neon-kanban";
import { localizeBoardColumns } from "./localize-board";

const translators = {
  phase: (key: string): string => `phase:${key}`,
  status: (key: string): string => `status:${key}`,
  knownPhases: new Set(["research", "final_review", "content"]),
  agentName: (role: string): string | undefined =>
    role === "design" ? "Davi" : undefined,
  rejectedColumn: "Rejected",
  untitled: "Sem título",
};

function column(phase: string, statuses: string[]): KanbanColumn {
  return {
    phase,
    status: phase,
    count: statuses.length,
    cards: statuses.map((statusKey, index) => ({
      id: `${phase}-${index}`,
      title: "Card",
      description: "",
      phase,
      phaseStatus: statusKey,
      statusKey,
    })),
  };
}

describe("localizeBoardColumns", () => {
  it("names columns by phase and cards by status label", () => {
    const [research, finalReview] = localizeBoardColumns(
      [
        column("research", ["awaiting_human"]),
        column("final_review", ["approved_for_publish", "rejected"]),
      ],
      translators,
    );
    expect(research!.status).toBe("phase:research");
    expect(research!.cards[0]!.phaseStatus).toBe("status:awaitingHuman");
    expect(finalReview!.status).toBe("phase:final_review");
    expect(finalReview!.cards.map((card) => card.phaseStatus)).toEqual([
      "status:readyToPublish",
      "status:rejected",
    ]);
  });

  /** Gherkin: tests/features/slides-step-ae0742.feature */
  // Scenario: The board says who works on a carousel
  it.each([
    ["images", { role: "design", name: "Davi" }],
    ["content", undefined],
    ["a_new_step", undefined],
    [null, undefined],
  ])("names who makes the step %s", (stepNow, worker) => {
    const running = column("content", ["in_progress"]);
    const [localized] = localizeBoardColumns(
      [
        {
          ...running,
          cards: running.cards.map((card) => ({ ...card, stepNow })),
        },
      ],
      translators,
    );
    expect(localized!.cards[0]!.worker).toEqual(worker);
  });

  it("titlecases unknown phases and statuses instead of throwing", () => {
    const [legacy] = localizeBoardColumns(
      [column("generating_images", ["some_new_status"])],
      translators,
    );
    expect(legacy!.status).toBe("Generating Images");
    expect(legacy!.cards[0]!.phaseStatus).toBe("Some New Status");
  });

  it("titles the rejected column and badges each card with its phase", () => {
    const rejected: KanbanColumn = {
      ...column("rejected", ["rejected", "rejected"]),
      cards: [
        { ...column("x", ["rejected"]).cards[0]!, phase: "content" },
        { ...column("x", ["rejected"]).cards[0]!, id: "y", phase: "legacy_x" },
      ],
    };
    const [localized] = localizeBoardColumns([rejected], translators);
    expect(localized!.status).toBe("Rejected");
    expect(localized!.cards.map((card) => card.phaseStatus)).toEqual([
      "phase:content",
      "Legacy X",
    ]);
  });

  /** Scenario: Card titles are readable */
  it("substitutes the untitled fallback for empty titles", () => {
    const [localized] = localizeBoardColumns(
      [
        {
          ...column("rejected", ["rejected"]),
          cards: [
            {
              id: "blank",
              title: "",
              description: "",
              phase: "brief",
              phaseStatus: "rejected",
              statusKey: "rejected",
            },
          ],
        },
      ],
      translators,
    );
    expect(localized!.cards[0]!.title).toBe("Sem título");
  });

  /** Scenario: Badges use semantic colors */
  it("fills the semantic badge variant and pulse from the raw status", () => {
    const [localized] = localizeBoardColumns(
      [
        column("final_review", [
          "awaiting_human",
          "in_progress",
          "approved_for_publish",
          "some_new_status",
        ]),
      ],
      translators,
    );
    const [need, live, ready, unknown] = localized!.cards;
    expect(need!.statusVariant).toBe("magenta");
    expect(need!.statusPulse).toBe(false);
    expect(live!.statusVariant).toBe("cyan");
    expect(live!.statusPulse).toBe(true);
    expect(ready!.statusVariant).toBe("teal");
    expect(unknown!.statusVariant).toBeUndefined();
  });
});

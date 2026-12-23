/** Gherkin: tests/features/person-text-passes-voice-ae0682.feature */
import { act, renderHook } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { EDITORIAL_PHASES } from "@/constants/editorial-workflow";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import type {
  EditorialWorkflowState,
  LocalizedSlideReview,
} from "@/modules/publishing";
import {
  useContentEdits,
  usePersonaShortfallDetail,
} from "./create-workflow-panel-state";

const LOW = { overall: 68 };

function slide(
  index: number,
  pt: Record<string, unknown> = {},
  en: Record<string, unknown> = {},
): LocalizedSlideReview {
  return {
    slide_index: index,
    slide_type: "summary",
    presentation_pt: {
      slide_type: "summary",
      heading: "O prazo",
      body: "Conta do aviso.",
      summary_points: [{ title: "Avisar", body: "a seguradora" }],
      ...pt,
    },
    presentation_en: {
      slide_type: "summary",
      heading: "The deadline",
      body: "It runs from the notice.",
      ...en,
    },
  };
}

function content(scores: Record<string, unknown>): EditorialWorkflowState {
  return {
    project_id: "p",
    current_phase: EDITORIAL_PHASES.CONTENT,
    phase_status: WORKFLOW_PHASE_STATUS.AWAITING_HUMAN,
    research_findings: [],
    outline: [],
    slide_drafts: [],
    localized_slides: [slide(1), slide(2)],
    status: "draft",
    persona_scores: scores,
  };
}

function gate(
  state: EditorialWorkflowState,
  edited?: LocalizedSlideReview[],
  personal = false,
): ReturnType<typeof usePersonaShortfallDetail> {
  const { result } = renderHook(() => {
    const edits = useContentEdits(state);
    const { rewritten } = edits;
    return {
      edits,
      voice: usePersonaShortfallDetail(state, { personal, rewritten }),
    };
  });
  if (edited) {
    act(() => {
      result.current.edits.setEditedContentSlides(edited);
    });
  }
  return result.current.voice;
}

describe("a company's held slide", () => {
  // Scenario: Rewriting the held slide opens the approval
  it.each([
    ["heading", { heading: "Quando conta o prazo" }],
    ["body", { body: "Conta da entrega dos papéis." }],
    ["a point", { summary_points: [{ title: "Avise", body: "a seguradora" }] }],
    ["the closing strip", { tldr_strip: "Guarde o protocolo." }],
  ])("opens the approval when %s changes", (_name, change) => {
    const voice = gate(content({ slide_2: LOW }), [slide(1), slide(2, change)]);
    expect(voice.personaApproveBlocked).toBe(false);
    expect(voice.personaShortfallDetail).toBeNull();
    expect(voice.personTextNote).toMatch(/^Rewritten by a person.*slide 2\./);
  });

  // Scenario: The saved text keeps the approval open
  it("stays open for a text the server marked", () => {
    const voice = gate(
      content({ slide_2: { ...LOW, person_text_sha256: "ab12" } }),
    );
    expect(voice.personaApproveBlocked).toBe(false);
    expect(voice.personTextNote).toContain("slide 2");
  });

  // Scenario: Another slide is still held
  it("names only the slide nobody rewrote", () => {
    const voice = gate(content({ slide_1: { overall: 65 }, slide_2: LOW }), [
      slide(1),
      slide(2, { body: "Outro texto." }),
    ]);
    expect(voice.personaApproveBlocked).toBe(true);
    expect(voice.personaShortfallDetail).toContain("Slide 1 (65/100)");
    expect(voice.personaShortfallDetail).not.toContain("Slide 2");
  });

  // Scenario: Only the bold or the English text changed
  it.each([
    ["bold", slide(2, { body: "Conta do  **aviso**." })],
    ["punctuation", slide(2, { body: "(conta) do aviso" })],
    ["English", slide(2, {}, { body: "Another text." })],
  ])("stays held when only the %s changes", (_name, changed) => {
    const voice = gate(content({ slide_2: LOW }), [slide(1), changed]);
    expect(voice.personaApproveBlocked).toBe(true);
    expect(voice.personTextNote).toBeNull();
  });

  // Scenario: The page says a person can rewrite the slide
  it("says the text can be rewritten by hand", () => {
    expect(gate(content({ slide_2: LOW })).personaShortfallDetail).toMatch(
      /rewrite the Portuguese text/,
    );
  });
});

describe("the personal studio", () => {
  // Scenario: The personal studio is as before
  it("holds a rewritten slide with the same notice", () => {
    const voice = gate(
      content({ slide_2: { ...LOW, person_text_sha256: "ab12" } }),
      [slide(1), slide(2, { body: "Outro texto." })],
      true,
    );
    expect(voice).toEqual({
      personaApproveBlocked: true,
      personaShortfallDetail:
        "Persona voice match is below 70/100 on Slide 2 (68/100). Revise these slides before approving.",
      personTextNote: null,
    });
  });
});

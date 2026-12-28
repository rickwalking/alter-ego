import { act } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@/test/utils";
import { deferred } from "@/test/deferred";
import en from "@/i18n/locales/en.json";
import { AiSuggestionPanel } from "./ai-suggestion-panel";

/** Gherkin: tests/features/loading-signs-studio-ae0771.feature. */

const authenticatedFetch = vi.hoisted(() =>
  vi.fn<(...args: unknown[]) => Promise<Response>>(),
);
vi.mock("@/lib/authenticated-fetch", () => ({ authenticatedFetch }));

const ACTIONS = en.blogEditorial.actions;
const WORK = [ACTIONS.improve, ACTIONS.shorten, ACTIONS.addOpinion];
const SUGGESTION = {
  suggestion_type: "shorten",
  suggested_text: "Shorter",
  explanation: "Fewer words",
};

function show(patch: { selectedText?: string; personaId?: string } = {}) {
  const onApplySuggestion = vi.fn();
  render(
    <AiSuggestionPanel
      postId="p-1"
      selectedText="Some text"
      onApplySuggestion={onApplySuggestion}
      {...patch}
    />,
  );
  return onApplySuggestion;
}

function button(name: string): HTMLElement {
  return screen.getByRole("button", { name });
}

beforeEach(() => {
  authenticatedFetch.mockReset();
});

describe("the writing suggestions", () => {
  // Scenario: Only the pressed button looks busy
  it.each(WORK)("marks only %s, and shows its text after", async (name) => {
    const answer = deferred<Response>();
    authenticatedFetch.mockReturnValue(answer.promise);
    const apply = show();
    fireEvent.click(button(name));
    expect(button(name)).toHaveAttribute("aria-busy", "true");
    for (const other of [...WORK, ACTIONS.applyImprovement]) {
      expect(button(other)).toBeDisabled();
      if (other !== name) {
        expect(button(other)).not.toHaveAttribute("aria-busy", "true");
      }
    }
    fireEvent.click(button(name));
    await act(async () => {
      answer.resolve(Response.json(SUGGESTION));
      await Promise.resolve();
    });
    expect(authenticatedFetch).toHaveBeenCalledTimes(1);
    fireEvent.click(button(ACTIONS.apply));
    expect(apply).toHaveBeenCalledWith("Shorter");
    expect(button(name)).toBeEnabled();
  });

  // Scenario: A button shows its work at once
  it("puts the better text in the post", async () => {
    authenticatedFetch.mockResolvedValue(
      Response.json({ improved_text: "Better" }),
    );
    const apply = show();
    fireEvent.click(button(ACTIONS.applyImprovement));
    await waitFor(() => expect(apply).toHaveBeenCalledWith("Better"));
  });

  // Scenario: An error brings the button back
  it("tells the error and can be pressed again", async () => {
    authenticatedFetch.mockResolvedValue(new Response(null, { status: 500 }));
    show();
    fireEvent.click(button(ACTIONS.shorten));
    await waitFor(() => expect(button(ACTIONS.shorten)).toBeEnabled());
    expect(screen.getByRole("alert")).toBeVisible();
  });

  it.each([
    [90, "Voice match: 90"],
    [20, "Voice match: 20"],
  ])("scores the voice of the new text: %i", async (overall, words) => {
    authenticatedFetch
      .mockResolvedValueOnce(Response.json(SUGGESTION))
      .mockResolvedValueOnce(Response.json({ overall }));
    show({ personaId: "voice" });
    fireEvent.click(button(ACTIONS.improve));
    expect(await screen.findByText(words)).toBeVisible();
  });

  it("waits for a selected text", () => {
    show({ selectedText: " " });
    expect(button(ACTIONS.improve)).toBeDisabled();
    expect(screen.getByText(en.blogEditorial.selectTextHint)).toBeVisible();
  });
});

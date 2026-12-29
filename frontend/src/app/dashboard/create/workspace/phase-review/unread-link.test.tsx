/** Gherkin: tests/features/read-given-links-ae0789.feature */
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { NextIntlClientProvider } from "next-intl";
import { describe, expect, it, vi } from "vitest";
import messages from "@/i18n/locales/pt.json";
import type { EditorialWorkflowState } from "@/modules/publishing";
import { ResearchPhaseReview } from "./research-phase-review";

vi.unmock("next-intl");

const ADDRESS = "https://example.com/post";
const READ = { source: "Página", key_points: ["Um fato"] };
const UNREAD = {
  source: "Artigo",
  url: ADDRESS,
  key_points: [],
  unread: true,
};

const STATE = {
  research_findings: [READ, UNREAD],
} as unknown as EditorialWorkflowState;

function show(onPasteText?: (position: number, text: string) => void): void {
  render(
    <NextIntlClientProvider locale="pt" messages={messages}>
      <ResearchPhaseReview state={STATE} onPasteText={onPasteText} />
    </NextIntlClientProvider>,
  );
}

describe("a link that was not read", () => {
  // Scenario: The person is told which link was not read
  it("names the link and offers one box", () => {
    show(vi.fn());
    expect(screen.getByRole("status")).toHaveTextContent(/não consegui ler/i);
    expect(screen.getByRole("link")).toHaveAttribute("href", ADDRESS);
    expect(screen.getAllByRole("textbox")).toHaveLength(1);
  });

  // Scenario: The pasted text is sent
  it("sends the text with the place of the link", async () => {
    const paste = vi.fn();
    show(paste);
    await userEvent.type(screen.getByLabelText(/Artigo/), " O texto. ");
    await userEvent.click(screen.getByRole("button"));
    expect(paste).toHaveBeenCalledWith(2, "O texto.");
  });

  // Scenario: Nothing is sent without a text
  it("waits for a text", async () => {
    show(vi.fn());
    await userEvent.type(screen.getByRole("textbox"), "  ");
    expect(screen.getByRole("button")).toBeDisabled();
  });

  // Scenario: A past step only tells
  it("has no box once the review is over", () => {
    show();
    expect(screen.getByRole("status")).toBeInTheDocument();
    expect(screen.queryByRole("textbox")).toBeNull();
  });
});

/** Gherkin: tests/features/real-sources-ae0782.feature */
import { render, screen } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import { describe, expect, it, vi } from "vitest";
import { FindingReference } from "./finding-reference";

vi.unmock("next-intl");

const ADDRESS = "https://example.com/post";

function show(finding: Record<string, unknown>): HTMLElement {
  return render(
    <NextIntlClientProvider locale="pt" messages={{}}>
      <FindingReference finding={finding} />
    </NextIntlClientProvider>,
  ).container;
}

describe("where a finding is from", () => {
  // Scenario: A finding of a page shows who, when and where
  it("shows the facts before a link", () => {
    const shown = show({
      url: ADDRESS,
      publisher: "Jornal",
      author: "Ana Lima",
      published: "2026-03-05",
    });

    expect(shown).toHaveTextContent(/^Jornal, Ana Lima, .*2026.*, https:/);
    expect(screen.getByRole("link")).toHaveAttribute("href", ADDRESS);
  });

  // Scenario: An unknown fact is left out
  it("shows only the address when nothing else is known", () => {
    expect(show({ url: ADDRESS, published: "ontem" }).textContent).toBe(
      ADDRESS,
    );
  });

  // Scenario: Typed text shows no source
  it.each([{}, { url: "" }, { url: "javascript:alert(1)" }])(
    "shows nothing for %j",
    (finding) => {
      expect(show(finding)).toBeEmptyDOMElement();
    },
  );
});

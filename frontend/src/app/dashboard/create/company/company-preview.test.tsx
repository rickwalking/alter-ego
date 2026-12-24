/** Gherkin: tests/features/dashboard-companies-ae0685.feature */
import { render, screen } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import { describe, expect, it, vi } from "vitest";
import pt from "@/i18n/locales/pt.json";
import { CompanyPreview } from "./company-preview";

vi.unmock("next-intl");

function show(profileKey: string): HTMLElement {
  return render(
    <NextIntlClientProvider locale="pt" messages={pt}>
      <CompanyPreview profileKey={profileKey} />
    </NextIntlClientProvider>,
  ).container;
}

describe("the reference deck of a company", () => {
  // Scenario: Choosing a company
  it.each(["seguros-de-vida", "seguros-teste"])(
    "shows the insurance deck for %s",
    (profileKey) => {
      show(profileKey);
      expect(
        screen.getByAltText("Slide 1: O nome no seu seguro ainda é o certo?"),
      ).toBeVisible();
    },
  );

  it("shows nothing for a company without one", () => {
    expect(show("nobody")).toBeEmptyDOMElement();
  });
});

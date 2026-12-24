import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { MarketingFooter } from "@/app/(public)/(marketing)/marketing-footer";
import type { Translator } from "@/app/(public)/(marketing)/types";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";

const { createTranslator } =
  await vi.importActual<typeof import("next-intl")>("next-intl");

const SOCIAL = [
  ["LinkedIn", "https://www.linkedin.com/in/pedro-marins-179971ba"],
  ["GitHub", "https://github.com/rickwalking"],
  ["Instagram", "https://www.instagram.com/pedromarins.ai"],
];

function show(locale: "en" | "pt"): void {
  const t = createTranslator({
    locale,
    messages: { en, pt }[locale],
    namespace: "home",
  }) as unknown as Translator;
  render(<MarketingFooter t={t} locale={locale} />);
}

describe("MarketingFooter", () => {
  // Scenario: The footer
  // Scenario: The marketing footer links the privacy policy
  it.each([
    [
      "en",
      [
        ["Services", "/#services"],
        ["Partners", "/partners"],
        ["Blog", "/blog"],
        ["Carousels", "/carousels"],
        ["Privacy", "/privacy"],
        ...SOCIAL,
      ],
    ],
    [
      "pt",
      [
        ["Serviços", "/#services"],
        ["Parceiros", "/partners"],
        ["Blog", "/blog"],
        ["Carrosséis", "/carousels"],
        ["Privacidade", "/privacidade"],
        ...SOCIAL,
      ],
    ],
  ] as const)("links every %s page and profile in order", (locale, links) => {
    show(locale);
    expect(
      screen
        .getAllByRole("link")
        .map((link) => [link.textContent, link.getAttribute("href")]),
    ).toEqual(links);
    expect(screen.getByText("© 2026 Pedro Marins")).toBeInTheDocument();
  });

  it("opens the profiles in a new tab", () => {
    show("en");
    for (const [name] of SOCIAL) {
      const link = screen.getByRole("link", { name });
      expect(link).toHaveAttribute("target", "_blank");
      expect(link).toHaveAttribute("rel", "noopener noreferrer");
    }
  });
});

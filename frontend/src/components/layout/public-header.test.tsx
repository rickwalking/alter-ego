import { render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { PublicHeaderBar } from "@/components/layout/public-header";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";

vi.mock("@/components/language-switcher", () => ({
  LanguageSwitcher: () => <div data-testid="language-switcher" />,
}));

const { createTranslator } =
  await vi.importActual<typeof import("next-intl")>("next-intl");

function show(locale: "en" | "pt"): HTMLElement {
  const t = createTranslator({
    locale,
    messages: { en, pt }[locale],
    namespace: "common",
  }) as (key: string) => string;
  return render(<PublicHeaderBar t={t} locale={locale} />).container;
}

const MENU = {
  en: ["Services", "Work", "Partners", "Carousels", "Blog", "About"],
  pt: ["Serviços", "Projetos", "Parceiros", "Carrosséis", "Blog", "Sobre"],
};
const TARGETS = [
  "/#services",
  "/#work",
  "/partners",
  "/carousels",
  "/blog",
  "/#about",
];

describe.each(["en", "pt"] as const)("PublicHeaderBar in %s", (locale) => {
  // Scenario: The menu
  // Scenario: The menu links the carousels
  it("lists the same pages in the menu bar and the small-screen menu", () => {
    const container = show(locale);
    const menus = Array.from(container.querySelectorAll("nav"));
    expect(menus).toHaveLength(2);
    for (const menu of menus) {
      expect(
        Array.from(menu.querySelectorAll("a")).map((link) => [
          link.textContent,
          link.getAttribute("href"),
        ]),
      ).toEqual(MENU[locale].map((label, index) => [label, TARGETS[index]]));
    }
  });

  // Scenario: The menu has a booking button
  it("has one booking button, outside both menus", () => {
    show(locale);
    const button = screen.getByRole("link", {
      name: { en: "Book a call", pt: "Agendar uma conversa" }[locale],
    });
    expect(button).toHaveAttribute("href", "/book");
    expect(button.closest("nav")).toBeNull();
    expect(button.closest("details")).toBeNull();
  });
});

describe("PublicHeaderBar", () => {
  // Scenario: The public header does not offer Login
  it("does not render a Login link", () => {
    show("en");
    const header = within(screen.getByRole("banner"));
    expect(
      header.queryByRole("link", { name: "Login", hidden: true }),
    ).not.toBeInTheDocument();
  });
});

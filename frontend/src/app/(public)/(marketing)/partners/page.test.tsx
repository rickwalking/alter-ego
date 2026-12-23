/** Gherkin: tests/features/partners-page-ae0673.feature */
import { render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { SERVICE_CATALOG } from "@/constants/service-catalog";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import { generateMetadata } from "./page";
import { PartnersView, loadPartners } from "./partners-view";

const visitor = vi.hoisted((): { locale: "en" | "pt" } => ({ locale: "en" }));
const MESSAGES = { en, pt };
const LANGUAGES = ["en", "pt"] as const;

vi.mock("@/i18n/request-locale", () => ({
  getRequestLocale: () => Promise.resolve(visitor.locale),
}));
vi.mock("next-intl/server", async () => {
  const { createTranslator } =
    await vi.importActual<typeof import("next-intl")>("next-intl");
  return {
    getTranslations: (namespace: "partners") =>
      Promise.resolve(
        createTranslator({
          locale: visitor.locale,
          messages: visitor.locale === "pt" ? pt : en,
          namespace,
        }),
      ),
  };
});

async function open(locale: "en" | "pt"): Promise<HTMLElement> {
  visitor.locale = locale;
  const { container } = render(<PartnersView {...await loadPartners()} />);
  return container;
}

beforeEach(() => {
  visitor.locale = "en";
});

describe.each(LANGUAGES)("the partner page in %s", (locale) => {
  const { partners } = MESSAGES[locale];

  // Scenario: Steps and terms
  it("shows the engagement steps in order", async () => {
    await open(locale);
    const steps = within(
      screen.getByRole("list", { name: partners.steps.title }),
    ).getAllByRole("listitem");
    const { call, assessment, scope, handover } = partners.steps.items;
    expect(steps.map((step) => step.textContent)).toEqual(
      [call, assessment, scope, handover].map(
        ({ name, text }, index) => `${index + 1}${name}${text}`,
      ),
    );
  });

  // Scenario: Steps and terms
  it("shows every term", async () => {
    await open(locale);
    const terms = Object.values(partners.terms.items);
    expect(terms).toHaveLength(4);
    const shown = screen
      .getAllByRole("term")
      .map((term) => [term.textContent, term.nextElementSibling?.textContent]);
    expect(shown).toEqual(terms.map(({ name, text }) => [name, text]));
  });

  // Scenario: Terms that the steps state
  it("states the NDA, the small first step and the rates in the steps", () => {
    const { call, assessment, scope } = partners.steps.items;
    expect(`${call.name} ${call.text}`).toMatch(/mutual NDA|NDA mútuo/);
    expect(assessment.text).toMatch(/larger project|projeto maior/);
    expect(scope.text).toMatch(/each project|cada projeto/);
  });

  // Scenario: Steps and terms
  it("names no price and promises no times", () => {
    expect(JSON.stringify(partners)).not.toMatch(
      /\$|USD|BRL|\d[.,]\d{3}|\bfree\b|gratuit|minut|within|em até/i,
    );
  });

  // Scenario: Ask for a partnership call
  it("books the partnership of the catalog", async () => {
    await open(locale);
    const calls = screen.getAllByRole("link", { name: partners.cta });
    const partner = SERVICE_CATALOG.find(({ id }) => id === "partner");
    expect(partner?.bookingPath).toBe("/book?service=partner");
    for (const call of calls) {
      expect(call).toHaveAttribute("href", partner?.bookingPath);
    }
  });

  // Scenario: Sample deliverable
  it("labels the sample as my own product and shows all of it", async () => {
    await open(locale);
    const { sample } = partners;
    const region = screen.getByRole("region", { name: sample.title });
    expect(region).toHaveTextContent(sample.label);
    for (const text of [
      sample.intro,
      sample.question.text,
      ...Object.values(sample.found.items),
      sample.missing.text,
      sample.next.text,
      sample.limits.text,
    ]) {
      expect(region).toHaveTextContent(text);
    }
  });
});

it.each([
  ["en", "/privacy", "AI engineering for agencies · Pedro Marins"],
  ["pt", "/privacidade", "Engenharia de IA para agências · Pedro Marins"],
] as const)(
  "links the %s policy and has its own title",
  async (locale, path, title) => {
    const container = await open(locale);
    expect(container.querySelector('a[href^="/priva"]')).toHaveAttribute(
      "href",
      path,
    );
    expect((await generateMetadata()).title).toBe(title);
  },
);

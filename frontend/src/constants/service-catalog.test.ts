/** Gherkin: tests/features/booking-page-ae0672.feature */
import { describe, expect, it, vi } from "vitest";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import { SERVICE_CATALOG } from "@/constants/service-catalog";
import { servicePriceText } from "@/lib/service-price";

const { createTranslator } =
  await vi.importActual<typeof import("next-intl")>("next-intl");

const MESSAGES = { en, pt };

function priceTexts(locale: "en" | "pt"): string[] {
  const t = createTranslator({
    locale,
    messages: MESSAGES[locale],
    namespace: "services",
  });
  return SERVICE_CATALOG.map((service) =>
    servicePriceText(t, service, locale).replaceAll("\u00a0", " "),
  );
}

describe("the service catalog", () => {
  it("holds the published offers under stable ids", () => {
    expect(SERVICE_CATALOG).toEqual([
      {
        id: "assessment",
        price: {
          amount: 1500,
          currency: "USD",
          unit: "assessment",
          type: "fixed",
          maxHours: null,
        },
        bookingPath: "/book?service=assessment",
      },
      {
        id: "sprint",
        price: {
          amount: 5000,
          currency: "USD",
          unit: "sprint",
          type: "from",
          maxHours: null,
        },
        bookingPath: "/book?service=sprint",
      },
      {
        id: "fractional",
        price: {
          amount: 3000,
          currency: "USD",
          unit: "month",
          type: "from",
          maxHours: 20,
        },
        bookingPath: "/book?service=fractional",
      },
      { id: "partner", price: null, bookingPath: "/book?service=partner" },
    ]);
  });

  // Scenario: Published price
  // Scenario: The partner service publishes no price
  it("reads amount, unit and price type in English", () => {
    expect(priceTexts("en")).toEqual([
      "$1,500 per assessment, fixed price",
      "From $5,000 per sprint",
      "From $3,000 per month, up to 20 hours",
      "Rate agreed per project",
    ]);
  });

  // Scenario: Published price
  // Scenario: The partner service publishes no price
  it("reads amount, unit and price type in Portuguese", () => {
    expect(priceTexts("pt")).toEqual([
      "US$ 1.500 por avaliação, preço fixo",
      "A partir de US$ 5.000 por sprint",
      "A partir de US$ 3.000 por mês, até 20 horas",
      "Valor combinado por projeto",
    ]);
  });

  it.each([
    ["en", en],
    ["pt", pt],
  ])("has a name and a summary for every service in %s", (_, messages) => {
    const ids = [...SERVICE_CATALOG.map(({ id }) => id), "unsure"].sort(
      (a, b) => a.localeCompare(b),
    );
    const { items } = messages.services;
    expect(Object.keys(items).sort((a, b) => a.localeCompare(b))).toEqual(ids);
    for (const item of Object.values(items)) {
      expect(item.name).not.toBe("");
      expect(item.summary).not.toBe("");
    }
  });

  it.each([
    ["en", en],
    ["pt", pt],
  ])("keeps amounts out of the %s texts", (_, messages) => {
    const texts = JSON.stringify([messages.services, messages.booking]);
    expect(texts).not.toMatch(/\$|1[.,]500|[35][.,]000/);
  });
});

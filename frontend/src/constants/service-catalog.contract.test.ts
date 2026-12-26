/**
 * The chat answers from the backend's own copy of the services, because the
 * two images are built apart. This test rebuilds that copy from what the site
 * publishes and fails when they differ.
 *
 * After an approved change: npx vitest run src/constants/service-catalog.contract.test.ts -u
 *
 * Gherkin: tests/features/chat-services-ae0676.feature
 */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it, vi } from "vitest";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";
import { PRICE_CURRENCY, SERVICE_CATALOG } from "@/constants/service-catalog";
import type { SupportedLocale } from "@/i18n/config";
import { servicePriceText } from "@/lib/service-price";

const { createTranslator } =
  await vi.importActual<typeof import("next-intl")>("next-intl");

const REPO_ROOT = resolve(import.meta.dirname, "../../..");
const COPY_PATH = "backend/src/rag_backend/agents/service_catalog.json";
const COPY_FILE = resolve(REPO_ROOT, COPY_PATH);

const PUBLISHED = {
  messages: { en, pt },
  services: SERVICE_CATALOG,
  currency: PRICE_CURRENCY,
  paths: {
    book: PUBLIC_ROUTE_PATHS.BOOK,
    partners: PUBLIC_ROUTE_PATHS.PARTNERS,
  },
};
type Published = typeof PUBLISHED;
type Messages = typeof en;
type Term = keyof Messages["partners"]["terms"]["items"];
type Step = keyof Messages["partners"]["steps"]["items"];

/** The backend copy of what the site publishes, as the text of its file. */
function backendCopy({
  messages,
  services,
  currency,
  paths,
}: Published): string {
  const both = (text: (source: Messages) => string) => ({
    en: text(messages.en),
    pt: text(messages.pt),
  });
  const priceText = (
    service: Published["services"][number],
    locale: SupportedLocale,
  ): string => {
    const t = createTranslator({
      locale,
      messages: messages[locale],
      namespace: "services",
    });
    return servicePriceText(t, service, locale).replaceAll("\u00a0", " ");
  };
  const terms = Object.keys(messages.en.partners.terms.items) as Term[];
  const steps = Object.keys(messages.en.partners.steps.items) as Step[];
  const copy = {
    currency,
    services: services.map((service) => ({
      ...service,
      name: both((source) => source.services.items[service.id].name),
      summary: both((source) => source.services.items[service.id].summary),
      priceText: {
        en: priceText(service, "en"),
        pt: priceText(service, "pt"),
      },
    })),
    firstCall: both((source) => source.booking.intro),
    partners: {
      intro: both((source) => source.partners.intro),
      steps: steps.map((step) => ({
        name: both((source) => source.partners.steps.items[step].name),
        text: both((source) => source.partners.steps.items[step].text),
      })),
      terms: terms.map((term) => ({
        name: both((source) => source.partners.terms.items[term].name),
        text: both((source) => source.partners.terms.items[term].text),
      })),
    },
    paths,
  };
  return `${JSON.stringify(copy, null, 2)}\n`;
}

type Edit = (draft: Published) => void;

/** What the site would publish after one edit. */
function edited(edit: Edit): Published {
  const draft = structuredClone(PUBLISHED);
  edit(draft);
  return draft;
}

const EDITS: Record<string, Edit> = {
  "the dollar amount": ({ services }) => {
    services[0]!.price!.amount.en = 1400;
  },
  "the amount in reais": ({ services }) => {
    services[1]!.price!.amount.pt = 7999;
  },
  "the unit": ({ services }) => {
    services[1]!.price!.unit = "month";
  },
  "the price type": ({ services }) => {
    services[0]!.price!.type = "from";
  },
  "the hours": ({ services }) => {
    services[2]!.price!.maxHours = 25;
  },
  "a price for the partnership": ({ services }) => {
    services[3]!.price = services[0]!.price;
  },
  "the booking path": ({ services }) => {
    services[0]!.bookingPath = "/book";
  },
  "a removed service": (draft) => {
    draft.services = draft.services.slice(1);
  },
  "a currency": ({ currency }) => {
    currency.pt = "USD";
  },
  "a service name": ({ messages }) => {
    messages.en.services.items.sprint.name = "Sprint";
  },
  "an exclusion": ({ messages }) => {
    messages.pt.services.items.sprint.summary = "Tudo incluído.";
  },
  "the price wording": ({ messages }) => {
    messages.en.services.price.fixed = "{amount} {unit}";
  },
  "the first call": ({ messages }) => {
    messages.en.booking.intro = "The first call takes an hour.";
  },
  "the partner intro": ({ messages }) => {
    messages.pt.partners.intro = "Outra.";
  },
  "a partner term": ({ messages }) => {
    messages.en.partners.terms.items.ownership.text = "It is yours at once.";
  },
  "a partner term name": ({ messages }) => {
    messages.pt.partners.terms.items.hours.name = "Horas";
  },
  "the NDA step": ({ messages }) => {
    messages.en.partners.steps.items.call.text = "No NDA.";
  },
  "the rate step": ({ messages }) => {
    messages.pt.partners.steps.items.scope.text = "Valor fixo.";
  },
  "a page path": ({ paths }) => {
    paths.partners = "/agencies" as typeof paths.partners;
  },
};

describe("the backend copy of the services", () => {
  // Scenario: The backend copy matches the published services
  it("is what the site publishes", async () => {
    await expect(backendCopy(PUBLISHED)).toMatchFileSnapshot(COPY_FILE);
  });

  // Scenario: A difference fails the test
  it.each(Object.entries(EDITS))("differs after a change to %s", (_, edit) => {
    expect(backendCopy(edited(edit))).not.toBe(readFileSync(COPY_FILE, "utf8"));
  });

  // Scenario: Either side runs the comparison
  it("is compared when only the backend copy changes", () => {
    const workflow = (name: string): string =>
      readFileSync(resolve(REPO_ROOT, ".github/workflows", name), "utf8");
    const [, frontendFilter] =
      /\n {12}frontend:\n((?: {14}- .+\n)+)/.exec(workflow("ci-gate.yml")) ??
      [];
    expect(frontendFilter).toContain(`- '${COPY_PATH}'`);
    const checks = workflow("frontend-quality-gates.yml");
    expect(checks.split(`- '${COPY_PATH}'`)).toHaveLength(2);
  });
});

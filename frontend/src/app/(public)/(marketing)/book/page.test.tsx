/** Gherkin: tests/features/booking-page-ae0672.feature */
import { render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import { BookingView, loadBooking } from "./booking-view";
import { generateMetadata } from "./page";

const visitor = vi.hoisted((): { locale: "en" | "pt" } => ({ locale: "en" }));
const LINKEDIN = "https://www.linkedin.com/in/pedro-marins-179971ba";

vi.mock("@/i18n/request-locale", () => ({
  getRequestLocale: () => Promise.resolve(visitor.locale),
}));
vi.mock("next-intl/server", async () => {
  const { createTranslator } =
    await vi.importActual<typeof import("next-intl")>("next-intl");
  return {
    getTranslations: (namespace: "booking") =>
      Promise.resolve(
        createTranslator({
          locale: visitor.locale,
          messages: visitor.locale === "pt" ? pt : en,
          namespace,
        }),
      ),
  };
});

async function open(service?: string | string[]): Promise<HTMLElement> {
  const { container } = render(<BookingView {...await loadBooking(service)} />);
  return container;
}

function current(): (string | null)[] {
  return screen
    .getAllByRole("link")
    .filter((link) => link.getAttribute("aria-current") === "true")
    .map((link) => link.textContent);
}

beforeEach(() => {
  visitor.locale = "en";
  vi.stubEnv("SCHEDULER_URL", "https://cal.com/someone/intro");
});
afterEach(() => vi.unstubAllEnvs());

describe("the booking page", () => {
  // Scenario: A link names a service
  it("selects the service of the link", async () => {
    await open("sprint");
    expect(current()).toEqual([en.services.items.sprint.name]);
    expect(screen.getByRole("status")).toHaveTextContent(
      en.services.items.sprint.name,
    );
  });

  // Scenario: Unknown service
  it.each([undefined, "nothing", ["sprint", "partner"]])(
    "selects Not sure yet for %j",
    async (service) => {
      await open(service);
      expect(current()).toEqual(["Not sure yet"]);
    },
  );

  // Scenario: Changing the service
  it("offers every service as a plain link", async () => {
    await open("sprint");
    const list = screen.getByRole("list", { name: en.booking.pickerTitle });
    const targets = within(list)
      .getAllByRole("link")
      .map((link) => link.getAttribute("href"));
    expect(targets).toEqual([
      "/book?service=assessment",
      "/book?service=sprint",
      "/book?service=fractional",
      "/book?service=partner",
      "/book",
    ]);
  });

  // Scenario: Published price
  it.each([
    ["en", "$1,500 per assessment, fixed price", "Prices are in US dollars."],
    ["pt", "R$ 2.500 por avaliação, preço fixo", "Os preços são em reais."],
  ] as const)("shows the prices in %s", async (locale, price, note) => {
    visitor.locale = locale;
    await open();
    expect(screen.getByText(price)).toBeInTheDocument();
    expect(screen.getByText(note)).toBeInTheDocument();
  });

  // Scenario: Service carried to the scheduler
  it("continues to the scheduler with the service", async () => {
    await open("sprint");
    expect(
      screen.getByRole("link", { name: en.booking.schedulerCta }),
    ).toHaveAttribute("href", "https://cal.com/someone/intro?service=sprint");
    expect(screen.queryByText(en.booking.unavailable)).toBeNull();
  });

  // Scenario: Scheduler link not configured
  it("offers LinkedIn alone without a scheduler link", async () => {
    vi.stubEnv("SCHEDULER_URL", "");
    const container = await open("sprint");
    expect(screen.queryByText(en.booking.schedulerCta)).toBeNull();
    expect(screen.getByText(en.booking.unavailable)).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: en.booking.linkedInCta }),
    ).toHaveAttribute("href", LINKEDIN);
    for (const link of container.querySelectorAll("a")) {
      expect(link.getAttribute("href")).toMatch(/^(\/|https:\/\/)/);
    }
  });

  it.each([
    ["en", "/privacy", "Book a call · Pedro Marins"],
    ["pt", "/privacidade", "Agendar uma conversa · Pedro Marins"],
  ] as const)(
    "links the %s privacy policy and has its own title",
    async (locale, path, title) => {
      visitor.locale = locale;
      const container = await open();
      const policies = container.querySelectorAll('a[href^="/priva"]');
      expect([...policies].map((link) => link.getAttribute("href"))).toEqual([
        path,
        path,
      ]);
      expect((await generateMetadata()).title).toBe(title);
    },
  );
});

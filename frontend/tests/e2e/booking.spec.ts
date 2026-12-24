/**
 * The booking page, the privacy pages and the language links, in both
 * languages, with and without JavaScript, and without a backend.
 * Run: npm run test:e2e:resilience (backend-free, own production servers).
 * Gherkin: tests/features/booking-page-ae0672.feature,
 * tests/features/language-links-ae0672.feature
 */
import type { Server } from "node:http";
import { expect, test, type Locator, type Page } from "@playwright/test";
import { APP_SERVERS, appUrl } from "./helpers/app-servers";
import {
  neverReplies,
  startFakeBackend,
  stopFakeBackend,
} from "./helpers/fake-backend";

const CONFIGURED = appUrl(APP_SERVERS.CONFIGURED);
const COMPANY = appUrl(APP_SERVERS.COMPANY);
const RENDER_BUDGET_MS = 3000;
const WIDTHS = [375, 768, 1440];
const MAX_TABS = 25;
const SCREENSHOTS = process.env.BOOKING_SCREENSHOT_DIR;

const TEXT = {
  en: {
    title: "Book a call",
    assessment: "AI assessment",
    sprint: "Prototype sprint",
    unsure: "Not sure yet",
    prices: [
      "$1,500 per assessment, fixed price",
      "From $5,000 per sprint",
      "From $3,000 per month, up to 20 hours",
      "Rate agreed per project",
    ],
    scheduler: "Choose a time on Cal.com",
    linkedIn: "Message me on LinkedIn",
    closed: "Online booking is not open yet",
  },
  pt: {
    title: "Agendar uma conversa",
    assessment: "Avaliação de IA",
    sprint: "Sprint de protótipo",
    unsure: "Não sei ainda",
    prices: [
      "R$ 2.500 por avaliação, preço fixo",
      "A partir de R$ 8.000 por sprint",
      "A partir de R$ 5.000 por mês, até 20 horas",
      "Valor combinado por projeto",
    ],
    scheduler: "Escolher um horário no Cal.com",
    linkedIn: "Mandar mensagem no LinkedIn",
    closed: "O agendamento online ainda não está aberto",
  },
} as const;
const LANGUAGES = ["en", "pt"] as const;

function heading(page: Page): Locator {
  return page.getByRole("heading", { level: 1 });
}

function selected(page: Page): Locator {
  return page.locator('main a[aria-current="true"]');
}

for (const javaScriptEnabled of [true, false]) {
  for (const lang of LANGUAGES) {
    const text = TEXT[lang];

    test.describe(`${lang}, JavaScript ${javaScriptEnabled ? "on" : "off"}`, () => {
      test.use({ javaScriptEnabled });

      // Scenario: Published price
      // Scenario: The partner service publishes no price
      test("shows every price", async ({ page }) => {
        await page.goto(`/book?lang=${lang}`);
        for (const price of text.prices) {
          await expect(page.getByText(price, { exact: true })).toBeVisible();
        }
      });

      // Scenario: A link names a service
      // Scenario: Changing the service
      // Scenario: Service carried to the scheduler
      test("changes the service and carries it on", async ({ page }) => {
        await page.goto(`${CONFIGURED}/book?service=sprint&lang=${lang}`);
        await expect(selected(page)).toHaveText(text.sprint);

        await page
          .getByRole("link", { name: text.assessment, exact: true })
          .click();

        await expect(selected(page)).toHaveText(text.assessment);
        await expect(heading(page)).toHaveText(text.title);
        await expect(
          page.getByRole("link", { name: text.scheduler }),
        ).toHaveAttribute(
          "href",
          "https://cal.com/example/intro?service=assessment",
        );
      });

      // Scenario: Unknown service
      test("selects Not sure yet for a missing or unknown service", async ({
        page,
      }) => {
        for (const query of ["", "&service=nothing"]) {
          await page.goto(`/book?lang=${lang}${query}`);
          await expect(selected(page)).toHaveText(text.unsure);
        }
      });

      // Scenario: Scheduler link not configured
      test("offers LinkedIn without a scheduler link", async ({ page }) => {
        await page.goto(`/book?service=sprint&lang=${lang}`);
        await expect(page.getByText(text.closed)).toBeVisible();
        await expect(
          page.getByRole("link", { name: text.linkedIn }),
        ).toBeVisible();
        await expect(page.locator('a[href*="cal.com"]')).toHaveCount(0);
      });
    });
  }
}

// Scenario: The backend does not answer
test.describe("without a working backend", () => {
  let backend: Server | undefined;
  test.afterEach(async () => {
    if (backend) await stopFakeBackend(backend);
    backend = undefined;
  });

  for (const hangs of [false, true]) {
    test(`renders in time when the backend ${hangs ? "hangs" : "refuses"}`, async ({
      page,
    }) => {
      if (hangs) backend = await startFakeBackend(neverReplies);
      await page.goto(`${CONFIGURED}/book?lang=en`, {
        timeout: RENDER_BUDGET_MS,
      });
      await expect(page.locator('main li a[href^="/book"]')).toHaveCount(5);
      await expect(
        page.getByRole("link", { name: TEXT.en.scheduler }),
      ).toBeVisible();
    });
  }
});

// Scenario: Keyboard only
test("can be used with the keyboard alone", async ({ page }) => {
  await page.goto(`${CONFIGURED}/book?lang=en`);
  const focused = page.locator(":focus");
  const tabTo = async (name: string): Promise<void> => {
    for (let step = 0; step < MAX_TABS; step += 1) {
      await page.keyboard.press("Tab");
      if ((await focused.textContent()) === name) break;
    }
    await expect(focused).toHaveText(name);
    await expect(focused).toHaveCSS("outline-style", "solid");
    await expect(focused).toHaveCSS("outline-width", "2px");
  };

  await tabTo(TEXT.en.sprint);
  await page.keyboard.press("Enter");
  await expect(selected(page)).toHaveText(TEXT.en.sprint);
  await expect(page.getByRole("status")).toContainText(TEXT.en.sprint);
  await tabTo(TEXT.en.scheduler);
  await expect(focused).toHaveAttribute("href", /\?service=sprint$/);
});

// Scenario: Small and large screens
for (const width of WIDTHS) {
  for (const [name, address] of [
    ["book-en", "/book?service=sprint&lang=en"],
    ["book-pt", "/book?service=sprint&lang=pt"],
    ["book-configured-en", `${CONFIGURED}/book?service=sprint&lang=en`],
    ["book-configured-pt", `${CONFIGURED}/book?service=sprint&lang=pt`],
    ["privacy", "/privacy"],
    ["privacidade", "/privacidade"],
  ] as const) {
    test(`${name} fits ${width} px`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      await page.goto(address);
      const overflow = await page.evaluate(
        () =>
          document.documentElement.scrollWidth -
          document.documentElement.clientWidth,
      );
      expect(overflow).toBe(0);
      if (SCREENSHOTS) {
        await page.screenshot({
          path: `${SCREENSHOTS}/${name}-${width}.png`,
          fullPage: true,
        });
      }
    });
  }
}

// Scenario: Company deployment
test("is not served on a company deployment", async ({ request }) => {
  for (const path of ["/book", "/privacy", "/privacidade"]) {
    const response = await request.get(`${COMPANY}${path}`, {
      maxRedirects: 0,
    });
    expect(response.status()).toBe(307);
    expect(response.headers().location).toContain("/dashboard/create");
  }
});

// Scenario: The menu has a booking button
test("is one click away from the header", async ({ page }) => {
  await page.goto("/partners?lang=en");
  await page
    .getByRole("banner")
    .getByRole("link", { name: "Book a call" })
    .click();
  await expect(page).toHaveURL(/\/book$/);
  await expect(heading(page)).toHaveText(TEXT.en.title);
});

test.describe("language links for a Portuguese visitor", () => {
  test.use({ locale: "pt-BR" });

  // Scenario: The link wins over the cookie and the browser
  // Scenario: The choice is remembered
  test("lang wins and is remembered", async ({ page }) => {
    await page.goto("/privacy");
    await expect(page.locator("html")).toHaveAttribute("lang", "pt");

    await page.goto("/book?lang=en");
    await expect(heading(page)).toHaveText(TEXT.en.title);
    await expect(page.locator("html")).toHaveAttribute("lang", "en");

    await page.goto("/book");
    await expect(heading(page)).toHaveText(TEXT.en.title);
    await page.goto("/?lang=pt");
    await expect(heading(page)).toContainText("Eu coloco IA no");
  });

  // Scenario: Invalid language
  test("an invalid lang is ignored", async ({ page, context }) => {
    await page.goto("/book?lang=fr");
    await expect(heading(page)).toHaveText(TEXT.pt.title);
    expect(await context.cookies()).toEqual([]);
  });
});

// Scenario: Switching language after a shared link
for (const [path, title, address] of [
  ["/book?lang=en&service=sprint", TEXT.pt.title, "/book?service=sprint"],
  ["/?lang=en", /Eu coloco IA no/, "/"],
] as const) {
  test(`the switcher works on ${path}`, async ({ page }) => {
    await page.goto(path);
    await page.getByRole("button", { name: "PT" }).click();
    await expect(heading(page)).toHaveText(title);
    await expect(page).toHaveURL(
      `${appUrl(APP_SERVERS.UNCONFIGURED)}${address}`,
    );
  });
}

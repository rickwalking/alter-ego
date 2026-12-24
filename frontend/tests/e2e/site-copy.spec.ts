/**
 * The homepage's headline, buttons and cards in both languages.
 * Run: npm run test:e2e:resilience (backend-free, own production servers).
 * Gherkin: tests/features/approved-site-copy-ae0683.feature
 */
import { expect, test, type Page } from "@playwright/test";
import { APP_SERVERS, appUrl } from "./helpers/app-servers";

const COMPANY = appUrl(APP_SERVERS.COMPANY);
/** Screen width, and how many columns the three small cards take in it. */
const CARD_COLUMNS = [
  [375, 1],
  [768, 1],
  [899, 1],
  [900, 3],
  [901, 3],
  [1440, 3],
] as const;
const BUTTON_WIDTHS = [375, 1024, 1440] as const;
const DESKTOP_WIDTH = 1440;
/** The pages with two buttons next to each other. /book has two only with a scheduler link. */
const BUTTON_PAIRS = [
  { path: "/", testId: "hero-actions" },
  {
    path: `${appUrl(APP_SERVERS.CONFIGURED)}/book`,
    testId: "booking-actions",
  },
] as const;
/** A button with one line of text is never this tall. */
const TWO_LINE_HEIGHT = 65;
const LANGUAGES = ["en", "pt"] as const;
const TEXT = {
  en: {
    headline: "I build AI into your product",
    call: "Book a call",
    chat: "Chat with my Alter-Ego",
    agencies: /^For Agencies/,
    partners: "AI engineering for agencies",
  },
  pt: {
    headline: "Eu coloco IA no seu produto",
    call: "Agendar uma conversa",
    chat: "Converse com meu Alter-Ego",
    agencies: /^Para Agências/,
    partners: "Engenharia de IA para agências",
  },
} as const;

async function sidewaysOverflow(page: Page): Promise<number> {
  return page.evaluate(
    () =>
      document.documentElement.scrollWidth -
      document.documentElement.clientWidth,
  );
}

for (const javaScriptEnabled of [true, false]) {
  for (const lang of LANGUAGES) {
    const text = TEXT[lang];

    test.describe(`${lang}, JavaScript ${javaScriptEnabled ? "on" : "off"}`, () => {
      test.use({ javaScriptEnabled });

      // Scenario: The homepage opens with what I do
      test("opens with the headline and two buttons", async ({ page }) => {
        await page.goto(`/?lang=${lang}`);
        await expect(
          page.getByRole("heading", { level: 1, name: text.headline }),
        ).toBeVisible();
        const buttons = page.getByTestId("hero-actions").getByRole("link");
        await expect(buttons).toHaveText([text.call, text.chat]);
        await expect(buttons.nth(0)).toHaveAttribute("href", "/book");
        await expect(buttons.nth(1)).toHaveAttribute("href", "/chat");
      });

      // Scenario: An agency finds its page
      test("leads an agency to its page", async ({ page }) => {
        await page.goto(`/?lang=${lang}`);
        await page.getByRole("link", { name: text.agencies }).click();
        await expect(page).toHaveURL(/\/partners$/);
        await expect(page.getByRole("heading", { level: 1 })).toHaveText(
          text.partners,
        );
      });
    });
  }
}

// Scenario: The cards line up
for (const [width, columns] of CARD_COLUMNS) {
  for (const lang of LANGUAGES) {
    test(`${lang} cards line up at ${width} px`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      await page.goto(`/?lang=${lang}`);
      const grid = page.getByTestId("feature-grid");
      const cards = await grid.getByRole("link").evaluateAll((links) =>
        links.map((link) => {
          const { left, width: cardWidth } = link.getBoundingClientRect();
          return { left: Math.round(left), width: Math.round(cardWidth) };
        }),
      );
      const [chat, ...others] = cards;
      const gridWidth = await grid.evaluate((node) =>
        Math.round(node.getBoundingClientRect().width),
      );
      expect(others).toHaveLength(3);
      expect(chat?.width).toBe(gridWidth);
      for (const card of others) {
        expect(Math.abs(card.width - (others[0]?.width ?? 0))).toBeLessThan(2);
      }
      expect(new Set(others.map(({ left }) => left)).size).toBe(columns);
      expect(await sidewaysOverflow(page)).toBe(0);
    });
  }
}

// Scenario: The buttons share one width
// Scenario: The buttons sit side by side on a desktop
for (const { path, testId } of BUTTON_PAIRS) {
  for (const width of BUTTON_WIDTHS) {
    for (const lang of LANGUAGES) {
      test(`${lang} ${testId} match at ${width} px`, async ({ page }) => {
        await page.setViewportSize({ width, height: 900 });
        await page.goto(`${path}?lang=${lang}`);
        const buttons = page.getByTestId(testId).getByRole("link");
        await expect(buttons).toHaveCount(2);
        const first = await buttons.nth(0).boundingBox();
        const second = await buttons.nth(1).boundingBox();
        if (!first || !second) throw new Error("a button is not visible");
        expect(Math.abs(first.width - second.width)).toBeLessThan(1);
        expect(Math.abs(first.height - second.height)).toBeLessThan(1);
        expect(second.height).toBeLessThan(TWO_LINE_HEIGHT);
        if (width === DESKTOP_WIDTH) {
          expect(Math.abs(first.y - second.y)).toBeLessThan(1);
        }
        expect(await sidewaysOverflow(page)).toBe(0);
      });
    }
  }
}

// Scenario: Company deployment
test("is not served on a company deployment", async ({ request }) => {
  const response = await request.get(`${COMPANY}/`, { maxRedirects: 0 });
  expect(response.status()).toBe(307);
  expect(response.headers().location).toContain("/dashboard/create");
});

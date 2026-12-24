/**
 * The partner page in both languages, with and without JavaScript, and
 * without a backend.
 * Run: npm run test:e2e:resilience (backend-free, own production servers).
 * Gherkin: tests/features/partners-page-ae0673.feature
 */
import type { Server } from "node:http";
import { expect, test, type Locator, type Page } from "@playwright/test";
import en from "../../src/i18n/locales/en.json" with { type: "json" };
import pt from "../../src/i18n/locales/pt.json" with { type: "json" };
import { APP_SERVERS, appUrl } from "./helpers/app-servers";
import {
  neverReplies,
  startFakeBackend,
  stopFakeBackend,
} from "./helpers/fake-backend";

const COMPANY = appUrl(APP_SERVERS.COMPANY);
const RENDER_BUDGET_MS = 3000;
const WIDTHS = [375, 768, 1440];
const MAX_TABS = 25;
const SCREENSHOTS = process.env.PARTNERS_SCREENSHOT_DIR;
const TEXT = {
  en: { ...en.partners, service: en.services.items.partner.name },
  pt: { ...pt.partners, service: pt.services.items.partner.name },
};
const LANGUAGES = ["en", "pt"] as const;

function heading(page: Page): Locator {
  return page.getByRole("heading", { level: 1 });
}

/** Every text of the page in one language is on screen. */
async function expectAllContent(
  page: Page,
  { steps, terms, sample }: (typeof TEXT)["en"],
): Promise<void> {
  const texts = [
    ...[...Object.values(steps.items), ...Object.values(terms.items)].flatMap(
      ({ name, text }) => [name, text],
    ),
    sample.label,
    sample.question.text,
    ...Object.values(sample.found.items),
    sample.missing.text,
    sample.next.text,
    sample.limits.text,
  ];
  for (const text of texts) {
    await expect(
      page.locator("main").getByText(text, { exact: true }).first(),
    ).toBeVisible();
  }
}

for (const javaScriptEnabled of [true, false]) {
  for (const lang of LANGUAGES) {
    const text = TEXT[lang];

    test.describe(`${lang}, JavaScript ${javaScriptEnabled ? "on" : "off"}`, () => {
      test.use({ javaScriptEnabled });

      // Scenario: Steps and terms
      // Scenario: Sample deliverable
      test("shows the steps, the terms and the sample", async ({ page }) => {
        await page.goto(`/partners?lang=${lang}`);
        await expect(heading(page)).toHaveText(text.title);
        await expectAllContent(page, text);
      });

      // Scenario: Ask for a partnership call
      test("asks for a partnership call", async ({ page }) => {
        await page.goto(`/partners?lang=${lang}`);
        await page.getByRole("link", { name: text.cta }).first().click();
        await expect(page).toHaveURL(/\/book\?service=partner$/);
        await expect(page.locator('main a[aria-current="true"]')).toHaveText(
          text.service,
        );
      });
    });
  }
}

// Scenario: The backend is down
test.describe("without a working backend", () => {
  let backend: Server | undefined;
  test.afterEach(async () => {
    if (backend) await stopFakeBackend(backend);
    backend = undefined;
  });

  for (const hangs of [false, true]) {
    test(`shows everything when the backend ${hangs ? "hangs" : "refuses"}`, async ({
      page,
    }) => {
      if (hangs) backend = await startFakeBackend(neverReplies);
      await page.goto("/partners?lang=en", { timeout: RENDER_BUDGET_MS });
      await expectAllContent(page, TEXT.en);
    });
  }
});

test.describe("for a Portuguese visitor", () => {
  test.use({ locale: "pt-BR" });

  // Scenario: Shared link in English
  test("lang=en wins over the browser and the cookie", async ({
    page,
    context,
    baseURL,
  }) => {
    await page.goto("/partners?lang=en");
    await expect(heading(page)).toHaveText(TEXT.en.title);
    await expect(page.locator("html")).toHaveAttribute("lang", "en");

    await context.addCookies([
      { name: "locale", value: "pt", url: baseURL ?? "" },
    ]);
    await page.goto("/partners?lang=en");
    await expect(heading(page)).toHaveText(TEXT.en.title);
  });

  // Scenario: Invalid language
  test("an invalid lang is ignored", async ({ page }) => {
    await page.goto("/partners?lang=fr");
    await expect(heading(page)).toHaveText(TEXT.pt.title);
  });
});

test("the language switcher works after a shared link", async ({ page }) => {
  await page.goto("/partners?lang=en");
  await page.getByRole("button", { name: "PT" }).click();
  await expect(heading(page)).toHaveText(TEXT.pt.title);
  await expect(page).toHaveURL(/\/partners$/);
});

// Scenario: Keyboard only
test("can be used with the keyboard alone", async ({ page }) => {
  await page.goto("/partners?lang=en");
  const focused = page.locator(":focus");
  for (let step = 0; step < MAX_TABS; step += 1) {
    await page.keyboard.press("Tab");
    if ((await focused.textContent()) === TEXT.en.cta) break;
  }
  await expect(focused).toHaveText(TEXT.en.cta);
  await expect(focused).toHaveCSS("outline-style", "solid");
  await expect(focused).toHaveCSS("outline-width", "2px");
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/book\?service=partner$/);
});

// Scenario: Small and large screens
for (const width of WIDTHS) {
  for (const lang of LANGUAGES) {
    test(`${lang} fits ${width} px`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      await page.goto(`/partners?lang=${lang}`);
      const overflow = await page.evaluate(
        () =>
          document.documentElement.scrollWidth -
          document.documentElement.clientWidth,
      );
      expect(overflow).toBe(0);
      if (SCREENSHOTS) {
        await page.screenshot({
          path: `${SCREENSHOTS}/partners-${lang}-${width}.png`,
          fullPage: true,
        });
      }
    });
  }
}

// Scenario: In the menu
test("is linked from the menu", async ({ page }) => {
  await page.goto("/?lang=en");
  await page
    .getByRole("banner")
    .getByRole("link", { name: "Partners" })
    .click();
  await expect(heading(page)).toHaveText(TEXT.en.title);
});

// Scenario: Company deployment
test("is not served on a company deployment", async ({ request }) => {
  const response = await request.get(`${COMPANY}/partners`, {
    maxRedirects: 0,
  });
  expect(response.status()).toBe(307);
  expect(response.headers().location).toContain("/dashboard/create");
});

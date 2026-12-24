/**
 * The latest carousels on the homepage, with and without their feed.
 * Run: npm run test:e2e:resilience (backend-free, own production servers).
 * Gherkin: tests/features/latest-carousels-on-homepage-ae0694.feature
 */
import type { RequestListener, Server } from "node:http";
import { expect, test, type Locator, type Page } from "@playwright/test";
import en from "../../src/i18n/locales/en.json" with { type: "json" };
import pt from "../../src/i18n/locales/pt.json" with { type: "json" };
import { APP_SERVERS, appUrl } from "./helpers/app-servers";
import {
  FAKE_CAROUSELS,
  neverReplies,
  repliesEmpty,
  repliesWithCarousels,
  repliesWithoutCarousels,
  startFakeBackend,
  stopFakeBackend,
} from "./helpers/fake-backend";

const COMPANY = appUrl(APP_SERVERS.COMPANY);
const RENDER_BUDGET_MS = 3000;
const SHOWN = 3;
const TEXT = { en, pt };
const COLUMNS = [
  [375, 1],
  [768, 3],
  [1440, 3],
] as const;
/** Where the section is far below the screen; a browser loads what is near. */
const PHONE = { width: 375, height: 667 };
const COVER_RATIO = 1.25;

let backend: Server | undefined;

test.afterEach(async () => {
  if (backend) await stopFakeBackend(backend);
  backend = undefined;
});

function section(page: Page): Locator {
  return page.getByTestId("latest-carousels");
}

function cardLinks(scope: Locator): Locator {
  return scope.locator('a[href^="/carousels/"]');
}

function hrefs(links: Locator): Promise<(string | null)[]> {
  return links.evaluateAll((nodes) =>
    nodes.map((node) => node.getAttribute("href")),
  );
}

test.describe("with published carousels", () => {
  test.beforeEach(async () => {
    backend = await startFakeBackend(repliesWithCarousels);
  });

  // Scenario: The three latest carousels
  for (const lang of ["en", "pt"] as const) {
    test(`shows the first three of the carousels page in ${lang}`, async ({
      page,
    }) => {
      const { work, carousels, posts } = TEXT[lang].home;
      await page.goto(`/?lang=${lang}`);
      await expect(page.getByRole("heading", { level: 2 })).toContainText([
        work.title,
        carousels.title,
        posts.title,
      ]);
      const cards = cardLinks(section(page));
      await expect(cards).toHaveCount(SHOWN);
      for (const [index, card] of FAKE_CAROUSELS.slice(0, SHOWN).entries()) {
        await expect(cards.nth(index)).toContainText(
          lang === "en" ? card.title_en : card.title,
        );
      }
      const shown = await hrefs(cards);

      await section(page).getByRole("link", { name: carousels.seeAll }).click();
      await expect(page).toHaveURL(/\/carousels$/);
      const all = cardLinks(page.getByRole("main"));
      await expect(all).toHaveCount(FAKE_CAROUSELS.length);
      expect((await hrefs(all)).slice(0, SHOWN)).toEqual(shown);
    });
  }

  // Scenario: The covers do not slow the page
  test("loads a cover near the screen, into its place", async ({ page }) => {
    await page.setViewportSize(PHONE);
    const covers: string[] = [];
    page.on("request", (request) => {
      if (request.url().includes("/images/slide_1.jpg"))
        covers.push(request.url());
    });
    await page.goto("/?lang=en", { waitUntil: "networkidle" });
    expect(covers).toEqual([]);
    const image = section(page).getByRole("img").first();
    const before = await image.boundingBox();
    expect((before?.height ?? 0) / (before?.width ?? 1)).toBeCloseTo(
      COVER_RATIO,
      1,
    );

    for (const cover of await section(page).getByRole("img").all()) {
      await cover.scrollIntoViewIfNeeded();
    }
    await expect.poll(() => covers.length).toBe(SHOWN);
    await expect(image).toHaveJSProperty("complete", true);
    const after = await image.boundingBox();
    expect(after?.height).toBeCloseTo(before?.height ?? 0, 0);
  });

  // Scenario: The section fits
  for (const [width, columns] of COLUMNS) {
    test(`fits ${width} px`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      await page.goto("/?lang=pt");
      const lefts = await section(page)
        .getByRole("listitem")
        .evaluateAll((nodes) =>
          nodes.map((node) => Math.round(node.getBoundingClientRect().left)),
        );
      expect(lefts).toHaveLength(SHOWN);
      expect(new Set(lefts).size).toBe(columns);
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBe(width);
    });
  }

  // Scenario: Company deployment
  test("is not on a company deployment", async ({ request }) => {
    const response = await request.get(`${COMPANY}/`, { maxRedirects: 0 });
    expect(response.status()).toBe(307);
    expect(await response.text()).not.toContain("Carrossel 1");
  });
});

// Scenario: The feed is empty, slow or down
const FAILURES: [string, RequestListener | null][] = [
  ["is empty", repliesEmpty],
  ["never replies", neverReplies],
  ["refuses connections", null],
];
for (const [name, listener] of FAILURES) {
  test(`leaves the section out when the feed ${name}`, async ({ page }) => {
    if (listener) backend = await startFakeBackend(listener);
    await page.goto("/?lang=en", { timeout: RENDER_BUDGET_MS });
    await expect(page.locator("footer")).toBeVisible();
    await expect(
      page.getByRole("heading", { name: en.home.about.title }),
    ).toHaveCount(1);
    await expect(section(page)).toHaveCount(0);
  });
}

// Scenario: Only the carousel feed fails
test("keeps the posts when only the carousels hang", async ({ page }) => {
  backend = await startFakeBackend(repliesWithoutCarousels);
  await page.goto("/?lang=en", { timeout: RENDER_BUDGET_MS });
  await expect(page.getByTestId("latest-posts")).toHaveCount(1);
  await expect(section(page)).toHaveCount(0);
});

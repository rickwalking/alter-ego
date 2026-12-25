/**
 * The carousels in the menu bar and the phone menu, and the room they take.
 * Run: npm run test:e2e:resilience (backend-free, own production servers).
 * MENU_SCREENSHOT_DIR also saves pictures of the menus.
 * Gherkin: tests/features/carousels-in-menu-ae0694.feature
 */
import { expect, test, type Locator } from "@playwright/test";
import en from "../../src/i18n/locales/en.json" with { type: "json" };
import pt from "../../src/i18n/locales/pt.json" with { type: "json" };

const NAV = { en: en.common.nav, pt: pt.common.nav };
const LANGUAGES = ["en", "pt"] as const;
const BAR_WIDTHS = [1024, 1280, 1440];
const PHONE = { width: 375, height: 667 };
const LINKS = 6;
/** The least room between two things in the bar, in px. */
const MIN_GAP = 12;
const MAX_LINE_HEIGHT = 32;
const SCREENSHOTS = process.env.MENU_SCREENSHOT_DIR;

interface Box {
  left: number;
  right: number;
  height: number;
}

/** The boxes of the texts themselves, so a text wider than its box counts. */
function textBoxes(links: Locator): Promise<Box[]> {
  return links.evaluateAll((nodes) =>
    nodes.map((node) => {
      const range = document.createRange();
      range.selectNodeContents(node);
      const { left, right, height } = range.getBoundingClientRect();
      return { left, right, height };
    }),
  );
}

for (const lang of LANGUAGES) {
  const nav = NAV[lang];

  // Scenario: The menu bar fits
  for (const width of BAR_WIDTHS) {
    test(`${lang} bar fits ${width} px`, async ({ page }) => {
      await page.setViewportSize({ width, height: 800 });
      await page.goto(`/partners?lang=${lang}`);
      const bar = page.getByRole("banner");
      await expect(page.getByTestId("public-menu")).toBeHidden();
      const items = bar.locator("a:visible, button:visible");
      await expect(items).toHaveCount(LINKS + 4);
      for (const { height } of await textBoxes(
        bar.getByRole("navigation").getByRole("link"),
      )) {
        expect(height).toBeLessThan(MAX_LINE_HEIGHT);
      }
      const boxes = await textBoxes(items);
      for (const [index, box] of boxes.entries()) {
        const next = boxes[index + 1];
        if (next) expect(next.left - box.right).toBeGreaterThan(MIN_GAP);
      }
      expect(boxes.at(-1)?.right).toBeLessThanOrEqual(width);
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBe(width);
      if (SCREENSHOTS) {
        await bar.screenshot({
          path: `${SCREENSHOTS}/header-${lang}-${width}.png`,
        });
      }
    });
  }

  // Scenario: The phone menu fits
  // Scenario: The menu links the carousels
  test(`${lang} phone menu fits and opens the carousels`, async ({ page }) => {
    await page.setViewportSize(PHONE);
    await page.goto(`/partners?lang=${lang}`);
    const menu = page.getByTestId("public-menu");
    await menu.locator("summary").click();
    const links = menu.getByRole("link");
    await expect(links).toHaveCount(LINKS);
    for (const link of await links.all()) {
      await expect(link).toBeInViewport({ ratio: 1 });
    }
    for (const box of await textBoxes(links)) {
      expect(box.height).toBeLessThan(MAX_LINE_HEIGHT);
      expect(box.right).toBeLessThanOrEqual(PHONE.width);
    }
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBe(PHONE.width);
    if (SCREENSHOTS) {
      await page.waitForTimeout(300);
      await page.screenshot({ path: `${SCREENSHOTS}/menu-${lang}-375.png` });
    }
    await links.filter({ hasText: nav.carousels }).click();
    await expect(page).toHaveURL(/\/carousels$/);
  });
}

/**
 * Gherkin: tests/features/slide-editor-ae0710.feature
 *
 * Runs against a real backend, for a finished carousel named in
 * `SLIDE_EDITOR_CAROUSEL_ID`. It leaves the carousel's files as they are.
 */
import { expect, test, type FrameLocator, type Page } from "@playwright/test";

const CAROUSEL_ID = process.env.SLIDE_EDITOR_CAROUSEL_ID;
const TYPED = " já";
const SAVE_TIMEOUT_MS = 15_000;

const slide = (page: Page): FrameLocator =>
  page.frameLocator('iframe[title^="Slide 1,"]');

async function expectSaved(page: Page): Promise<void> {
  await expect(page.locator("header [role=status]")).toHaveText(
    /All changes saved|Tudo salvo/,
    { timeout: SAVE_TIMEOUT_MS },
  );
}

test.describe("the slide editor", () => {
  test.skip(!CAROUSEL_ID, "SLIDE_EDITOR_CAROUSEL_ID names no carousel");

  test.beforeEach(async ({ page }) => {
    await page.goto(`/dashboard/create/${CAROUSEL_ID ?? ""}/editor`);
  });

  for (const width of [1440, 390]) {
    // Scenario: Typing on the slide
    // Scenario: Undo and redo
    test(`types on the slide and takes it back, ${String(width)} wide`, async ({
      page,
    }) => {
      await page.setViewportSize({ width, height: 844 });
      const title = slide(page).locator('[data-edit="heading"]');
      await expect(title).toBeVisible();
      const reopen = page.getByRole("button", {
        name: /Reopen slide|Reabrir slide/,
      });
      if (await reopen.isVisible()) {
        await reopen.click();
      }
      await expect(title).toHaveAttribute("contenteditable");
      const before = await title.innerText();

      await title.click();
      await page.keyboard.press("Control+End");
      await page.keyboard.type(TYPED);
      await expect(title).toHaveText(new RegExp(`${TYPED}$`));
      await expectSaved(page);
      await page.reload();
      await expect(title).toHaveText(new RegExp(`${TYPED}$`));

      await title.click();
      await page.keyboard.press("Control+End");
      for (let left = TYPED.length; left > 0; left -= 1) {
        await page.keyboard.press("Backspace");
      }
      await expectSaved(page);
      await page.keyboard.press("Control+z");
      await expect(title).toHaveText(new RegExp(`${TYPED}$`));
      await page.keyboard.press("Control+Shift+z");
      await expect(title).not.toHaveText(new RegExp(`${TYPED}$`));
      await expectSaved(page);
      expect((await title.innerText()).trim()).toBe(before.trim());
    });
  }
});

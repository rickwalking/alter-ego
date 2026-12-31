/**
 * Gherkin: tests/features/slide-colors-ae0758.feature
 *
 * The large slide of the editor beside the page the files are made from, for every
 * design. The pages are drawn by the backend (`backend/tests/support/editor_pages.py`),
 * so a new design is here as soon as it is registered. No backend is needed.
 */
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { expect, test, type Locator, type Page } from "@playwright/test";
import { openEditor, type SlideTexts } from "./helpers/editor-api";

const PAGES = join(__dirname, "fixtures/editor");
const SLIDE = ".ig-slide-inner";
const LIVE = "iframe[data-live-slide]";
const RED = "#ff0000";

interface Deck {
  texts: SlideTexts;
  colors: string[][];
}

/** The colour of the slide and of every element on it that holds words. */
function colorsOn(slide: Element): string[] {
  const holding = [...slide.querySelectorAll("*")].filter((each) =>
    [...each.childNodes].some(
      ({ nodeType, textContent }) => nodeType === 3 && textContent?.trim(),
    ),
  );
  return [slide, ...holding].map(
    (each) =>
      `${each === slide ? "slide" : each.textContent.trim()}: ${getComputedStyle(each).color}`,
  );
}

/** What the files show, read from the page they are made from. */
async function filesOf(page: Page, drawing: string): Promise<Deck> {
  await page.route("https://fonts.googleapis.com/**", (route) => route.abort());
  await page.setContent(drawing);
  const slides = await page.locator(SLIDE).all();
  const texts = await Promise.all(
    slides.map((slide) =>
      slide
        .locator("[data-edit]")
        .evaluateAll((all) =>
          Object.fromEntries(
            all.map((each) => [
              each.getAttribute("data-edit") ?? "",
              each.textContent,
            ]),
          ),
        ),
    ),
  );
  const colors = await Promise.all(
    slides.map((slide) => slide.evaluate(colorsOn)),
  );
  return { texts, colors };
}

const stage = (page: Page): Locator => page.frameLocator(LIVE).locator(SLIDE);

for (const file of readdirSync(PAGES)) {
  // Scenario: The slide in the editor has the colours of the files
  test(`the editor shows the colours of the files: ${file}`, async ({
    page,
    context,
  }) => {
    const drawing = readFileSync(join(PAGES, file), "utf8");
    const plain = await context.newPage();
    const { texts, colors } = await filesOf(plain, drawing);
    await plain.close();
    expect(colors.length).toBeGreaterThan(5);

    await openEditor(page, drawing, texts);
    for (const [at, expected] of colors.entries()) {
      await expect(page.locator(LIVE)).toHaveAttribute(
        "title",
        new RegExp(`^Slide ${String(at + 1)}\\b`),
      );
      await expect
        .poll(() => stage(page).evaluate(colorsOn), {
          message: `slide ${String(at + 1)}`,
        })
        .toEqual(expected);
      if (at < colors.length - 1) {
        await page.getByRole("button", { name: /Next slide|Próximo/ }).click();
      }
    }
  });
}

// Scenario: The slide in the editor has the colours of the files
test("a colour that is taken back leaves the design's own", async ({
  page,
  context,
}) => {
  const drawing = readFileSync(
    join(PAGES, "o_vale_acende-invited.html"),
    "utf8",
  );
  const plain = await context.newPage();
  const { texts, colors } = await filesOf(plain, drawing);
  await plain.close();
  await openEditor(page, drawing, texts);
  await page.getByRole("button", { name: /^(Look|Visual)$/ }).click();
  const swatch = page.getByLabel(/^(Texts|Textos)$/);
  await swatch.fill(RED);
  const heading = stage(page).locator('[data-edit="heading"]');
  await expect(heading).toHaveCSS("color", "rgb(255, 0, 0)");
  await page
    .getByRole("button", { name: /^(Remove the color|Tirar a cor)/ })
    .first()
    .click();
  await expect.poll(() => stage(page).evaluate(colorsOn)).toEqual(colors[0]);
});

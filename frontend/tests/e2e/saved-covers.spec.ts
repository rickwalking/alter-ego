/**
 * Using a saved cover again, in the create form and on the publish step.
 * Run: npm run test:e2e:resilience (backend-free, own production servers).
 * Set SAVED_COVERS_SHOTS to a folder to keep a picture of each screen.
 * Gherkin: tests/features/saved-covers-ae0688.feature and
 * tests/features/saved-covers-follow-ups-ae0702.feature
 */
import { expect, test, type Locator, type Page } from "@playwright/test";
import en from "../../src/i18n/locales/en.json" with { type: "json" };
import pt from "../../src/i18n/locales/pt.json" with { type: "json" };
import {
  LOCK_VERSION,
  STUDIO_PHOTO,
  STUDIO_PROJECT,
  openStudio,
} from "./helpers/studio-api";
import { LOCALE_COOKIE } from "../../src/i18n/locale";

const TEXT = { en, pt };
const LANGS = ["en", "pt"] as const;
type Lang = (typeof LANGS)[number];
const WIDTHS = [
  ["desktop", 1440],
  ["375", 375],
] as const;
const HEIGHT = 900;
const PAGE_SIZE = 12;
/** A failed list is asked for again a few times before the page says so. */
const RETRIES_MS = 20_000;
const SHOTS = process.env.SAVED_COVERS_SHOTS;

/** The card that holds the cover choices. */
async function shot(choices: Locator, name: string): Promise<void> {
  if (SHOTS) {
    const card = choices.locator("..");
    await card.screenshot({ path: `${SHOTS}/${name}.png` });
  }
}

async function chooseLanguage(page: Page, lang: Lang): Promise<void> {
  await page
    .context()
    .addCookies([
      { name: LOCALE_COOKIE, value: lang, domain: "localhost", path: "/" },
    ]);
}

/** Nothing is wider than the screen. */
async function fits(page: Page): Promise<void> {
  const extra = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  expect(extra).toBeLessThanOrEqual(0);
}

/** Text fields are named by their label and a hint. */
function field(page: Page, label: string): Locator {
  const start = label.replaceAll(/[()]/g, String.raw`\$&`);
  return page.getByRole("textbox", { name: new RegExp(`^${start}`) });
}

async function openForm(page: Page, lang: Lang): Promise<void> {
  const { form, mode, pov } = TEXT[lang].create;
  await chooseLanguage(page, lang);
  await page.goto("/dashboard/create");
  await page.getByRole("radio", { name: mode.pov.desc }).click();
  await field(page, form.topicLabel).fill("Agentes");
  await field(page, form.audienceLabel).fill("Devs");
  await field(page, pov.thesisLabel).fill("Testes");
}

async function openPublish(page: Page, lang: Lang): Promise<void> {
  await chooseLanguage(page, lang);
  await page.goto(`/dashboard/create/${STUDIO_PROJECT}?step=review`);
  await page
    .getByRole("button", { name: TEXT[lang].reviewPage.cover.change })
    .click();
}

function source(page: Page, lang: Lang, kind: "saved" | "new"): Locator {
  const { desc } = TEXT[lang].create.cover[kind];
  return page.getByRole("radio", { name: desc });
}

function sources(page: Page, lang: Lang): Locator {
  const { title } = TEXT[lang].create.cover;
  return page.getByRole("radiogroup", { name: title, exact: true });
}

function options(page: Page, lang: Lang): Locator {
  const { title } = TEXT[lang].publish.coverPicker;
  return page.getByRole("radiogroup", { name: title, exact: true });
}

function covers(page: Page, lang: Lang): Locator {
  const { title } = TEXT[lang].publish.savedCovers;
  return page
    .getByRole("radiogroup", { name: title, exact: true })
    .getByRole("radio");
}

for (const lang of LANGS) {
  for (const [size, width] of WIDTHS) {
    test.describe(`${lang} at ${size}`, () => {
      test.use({ viewport: { width, height: HEIGHT } });

      // Scenario: Create a carousel with a saved cover
      test("creates a carousel with a saved cover", async ({ page }) => {
        const studio = await openStudio(page, PAGE_SIZE + 2);
        const copy = TEXT[lang].publish.savedCovers;
        await openForm(page, lang);
        await source(page, lang, "saved").click();
        await expect(covers(page, lang)).toHaveCount(PAGE_SIZE);
        await shot(sources(page, lang), `create-saved-${lang}-${size}`);

        await page
          .getByRole("button", { name: copy.more.replace("{count}", "2") })
          .click();
        await expect(covers(page, lang)).toHaveCount(PAGE_SIZE + 2);
        await covers(page, lang).nth(1).click();
        await expect(covers(page, lang).nth(1)).toBeChecked();
        await fits(page);

        await page
          .getByRole("button", { name: TEXT[lang].create.form.startCarousel })
          .click();
        await expect.poll(() => studio.calls.length).toBe(1);
        expect(studio.calls[0]).toMatchObject({
          method: "POST",
          path: "/api/carousels",
          body: {
            hook_asset_id: STUDIO_PHOTO,
            saved_cover_id: studio.coverIds[1],
          },
        });
      });

      // Scenario: Create a carousel with a new cover
      test("asks before a new cover is generated", async ({ page }) => {
        await openStudio(page, 2);
        const { cover, coverIdeas, form } = TEXT[lang].create;
        await openForm(page, lang);
        await source(page, lang, "new").click();
        await page
          .getByRole("textbox", { name: coverIdeas.label })
          .fill("Num café");
        const start = page.getByRole("button", { name: form.startCarousel });
        await expect(start).toBeDisabled();
        await page.getByRole("checkbox", { name: cover.consent }).check();
        await expect(start).toBeEnabled();
        await fits(page);
        await shot(sources(page, lang), `create-new-${lang}-${size}`);
      });

      // Scenario: No saved covers yet
      test("says where the covers will be", async ({ page }) => {
        await openStudio(page, 0);
        await openForm(page, lang);
        await source(page, lang, "saved").click();
        const { empty } = TEXT[lang].publish.savedCovers;
        await expect(page.getByText(empty)).toBeVisible();
        await shot(sources(page, lang), `create-empty-${lang}-${size}`);
      });

      // Scenario: Hide a cover and take it back
      // Scenario: Use a saved cover on the publish step
      test("hides, brings back and uses a cover on the publish step", async ({
        page,
      }) => {
        const studio = await openStudio(page, 5);
        const copy = TEXT[lang].publish.savedCovers;
        await openPublish(page, lang);
        await expect(covers(page, lang)).toHaveCount(5);
        await page
          .getByRole("button", {
            name: copy.hideLabel.replace("{number}", "1"),
            exact: true,
          })
          .click();
        await expect(covers(page, lang)).toHaveCount(4);
        await expect(page.getByText(copy.hidden)).toBeVisible();
        await shot(options(page, lang), `publish-hidden-${lang}-${size}`);
        await page.getByRole("button", { name: copy.undo }).click();
        await expect(covers(page, lang)).toHaveCount(5);

        await covers(page, lang).nth(2).click();
        await expect(covers(page, lang).nth(2)).toBeChecked();
        await fits(page);
        await shot(options(page, lang), `publish-saved-${lang}-${size}`);
        expect(studio.calls.at(-1)).toEqual({
          method: "PUT",
          path: `/api/carousels/${STUDIO_PROJECT}/cover`,
          body: {
            asset_id: studio.coverIds[2],
            expected_version: LOCK_VERSION,
          },
        });
      });

      // Scenario: The saved covers are loading on the publish step
      // Scenario: The saved covers do not load on the publish step
      for (const [answer, key] of [
        ["loading", "loading"],
        ["failed", "loadFailed"],
      ] as const) {
        test(`publish step with the saved covers ${answer}`, async ({
          page,
        }) => {
          await openStudio(page, 5, answer);
          await openPublish(page, lang);
          const copy = TEXT[lang].publish.savedCovers;
          await expect(page.getByText(copy[key])).toBeVisible({
            timeout: RETRIES_MS,
          });
          await fits(page);
          await shot(options(page, lang), `publish-${answer}-${lang}-${size}`);
        });
      }

      // Scenario: No empty block on someone else's carousel
      test("shows no empty block without covers of one's own", async ({
        page,
      }) => {
        await openStudio(page, 5, "not mine");
        const answered = page.waitForResponse("**/api/carousels/saved-covers");
        await openPublish(page, lang);
        await answered;
        const { title } = TEXT[lang].publish.savedCovers;
        await expect(page.getByRole("heading", { name: title })).toHaveCount(0);
        await shot(options(page, lang), `publish-not-mine-${lang}-${size}`);
      });

      // Scenario: The arrow keys move between the covers
      // Scenario: The keyboard keeps its place after "Hide"
      // Scenario: The last cover can be taken back
      test("keeps the keyboard's place", async ({ page }) => {
        const studio = await openStudio(page, 2);
        await openPublish(page, lang);
        const copy = TEXT[lang].publish.savedCovers;
        const undo = page.getByRole("button", { name: copy.undo });
        await covers(page, lang).first().focus();
        await page.keyboard.press("ArrowRight");
        await expect(covers(page, lang).nth(1)).toBeFocused();
        expect(studio.calls).toEqual([]);

        await page.keyboard.press("Tab");
        await page.keyboard.press("Enter");
        await expect(covers(page, lang)).toHaveCount(1);
        await expect(undo).toBeFocused();
        await shot(options(page, lang), `publish-focus-${lang}-${size}`);
        await page.keyboard.press("Enter");
        await expect(covers(page, lang).nth(1)).toBeFocused();

        await page.keyboard.press("ArrowLeft");
        await page.keyboard.press("Tab");
        await page.keyboard.press("Enter");
        await expect(undo).toBeFocused();
        await page.keyboard.press("Shift+Tab");
        await page.keyboard.press("Enter");
        await expect(covers(page, lang)).toHaveCount(0);
        await expect(undo).toBeFocused();
      });
    });
  }
}

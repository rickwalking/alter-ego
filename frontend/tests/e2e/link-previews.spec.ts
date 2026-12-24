/**
 * What a shared link and a search engine read from the commercial pages.
 * Run: npm run test:e2e:resilience (backend-free, own production servers).
 * Gherkin: tests/features/link-previews-ae0675.feature
 */
import { expect, test, type Page } from "@playwright/test";
import en from "../../src/i18n/locales/en.json" with { type: "json" };
import pt from "../../src/i18n/locales/pt.json" with { type: "json" };
import { APP_SERVERS, appUrl } from "./helpers/app-servers";

const COMPANY = appUrl(APP_SERVERS.COMPANY);
const SITE = "https://marinssolutions.com";
const TITLE_SUFFIX = " · Pedro Marins";
const MESSAGES = { en, pt };

/** Path, the languages it is written in, and its texts. */
const PAGES = [
  ["/", ["en", "pt"], "home", (m: typeof en) => m.home.hero.subtitle],
  ["/partners", ["en", "pt"], "partners", (m: typeof en) => m.partners.intro],
  ["/book", ["en", "pt"], "book", (m: typeof en) => m.booking.intro],
  ["/privacy", ["en"], "privacy", (m: typeof en) => m.privacy.data.closing],
  ["/privacidade", ["pt"], "privacy", (m: typeof en) => m.privacy.data.closing],
] as const;

/** The one value of a tag: a second tag of the same name fails the test. */
async function content(page: Page, name: string): Promise<string | null> {
  return page
    .locator(`head meta[property="${name}"], head meta[name="${name}"]`)
    .getAttribute("content");
}

test.use({ javaScriptEnabled: false });

for (const [path, languages, key, describe] of PAGES) {
  for (const lang of languages) {
    // Scenario: Shared page
    // Scenario: Canonical URL
    test(`${path} in ${lang} has its own preview`, async ({ page }) => {
      await page.goto(`${path}?lang=${lang}&service=sprint`);
      const title = `${MESSAGES[lang].pageTitles[key]}${TITLE_SUFFIX}`;
      const description = describe(MESSAGES[lang]);
      const image = `${SITE}/link-preview-${lang}.png`;

      await expect(page).toHaveTitle(title);
      expect(await content(page, "description")).toBe(description);
      for (const network of ["og", "twitter"]) {
        expect(await content(page, `${network}:title`)).toBe(title);
        expect(await content(page, `${network}:description`)).toBe(description);
        expect(await content(page, `${network}:image`)).toBe(image);
      }
      expect(await content(page, "twitter:card")).toBe("summary_large_image");
      await expect(page.locator('link[rel="canonical"]')).toHaveAttribute(
        "href",
        path === "/" ? SITE : `${SITE}${path}`,
      );
    });
  }
}

// Scenario: Shared page
for (const lang of ["en", "pt"]) {
  test(`serves the ${lang} image`, async ({ request }) => {
    const response = await request.get(`/link-preview-${lang}.png`);
    expect(response.status()).toBe(200);
    expect(response.headers()["content-type"]).toBe("image/png");
  });
}

// Scenario: The new pages are in the sitemap
// Scenario: The empty blog stays in the sitemap
test("lists the pages in the sitemap", async ({ request }) => {
  const xml = await (await request.get("/sitemap.xml")).text();
  for (const path of [
    "/partners",
    "/book",
    "/privacy",
    "/privacidade",
    "/blog",
  ]) {
    expect(xml).toContain(`<loc>${SITE}${path}</loc>`);
  }
  expect(xml).not.toContain(`${SITE}/blog/`);
});

// Scenario: The old mock-up is gone
test("the old mock-up is not found and nothing links to it", async ({
  page,
}) => {
  const response = await page.goto("/redesign.html");
  expect(response?.status()).toBe(404);
  for (const carousel of ["deepseek", "spacex"]) {
    await page.goto(`/carousel-${carousel}/index.html`);
    await page.getByRole("link", { name: "Back", exact: true }).click();
    await expect(page).toHaveURL(/\/carousels$/);
  }
});

// Scenario: Company deployment
test("a company has no sitemap and no preview", async ({ request }) => {
  for (const file of ["sitemap.xml", "link-preview-en.png"]) {
    const response = await request.get(`${COMPANY}/${file}`);
    expect(response.status()).toBe(404);
  }
  const robots = await (await request.get(`${COMPANY}/robots.txt`)).text();
  expect(robots).toContain("Disallow: /");
  expect(robots).not.toContain("Sitemap");
});

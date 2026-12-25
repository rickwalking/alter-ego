/**
 * The homepage, the menu and the footer against production servers.
 * Run: npm run test:e2e:resilience (backend-free, own production servers).
 * HOME_SCREENSHOT_DIR also saves pictures of the page.
 * Gherkin: tests/features/launch-homepage-ae0674.feature
 */
import type { Server } from "node:http";
import { expect, test, type Locator, type Page } from "@playwright/test";
import en from "../../src/i18n/locales/en.json" with { type: "json" };
import pt from "../../src/i18n/locales/pt.json" with { type: "json" };
import {
  repliesWithPosts,
  startFakeBackend,
  stopFakeBackend,
} from "./helpers/fake-backend";

const TEXT = { en, pt };
const LANGUAGES = ["en", "pt"] as const;
const OFFERS = ["assessment", "sprint", "fractional"] as const;
const WIDTHS = [320, 375, 768, 1024, 1440];
const PHONE = { width: 375, height: 667 };
const SECTIONS = [
  ["services", "services"],
  ["work", "work"],
  ["about", "about"],
] as const;
const PUBLIC_PAGES = ["/", "/partners", "/book", "/blog", "/privacy", "/chat"];
const HEADER_HEIGHT_LIMIT = 90;
const MAX_TABS = 60;
const SCREENSHOTS = process.env.HOME_SCREENSHOT_DIR;

let backend: Server | undefined;

test.beforeEach(async () => {
  backend = await startFakeBackend(repliesWithPosts);
});
test.afterEach(async () => {
  if (backend) await stopFakeBackend(backend);
  backend = undefined;
});

function header(page: Page): Locator {
  return page.getByRole("banner");
}

function menu(page: Page): Locator {
  return page.getByTestId("public-menu");
}

function menuButton(page: Page): Locator {
  return menu(page).locator("summary");
}

function frames(page: Page): Locator {
  return page.getByTestId("workflow-frames");
}

/** The workflow's animations, as the browser runs them. */
function playStates(page: Page): Promise<string[]> {
  return frames(page).evaluate((node) =>
    node.getAnimations({ subtree: true }).map(({ playState }) => playState),
  );
}

function sidewaysOverflow(page: Page): Promise<number> {
  return page.evaluate(
    () =>
      document.documentElement.scrollWidth -
      document.documentElement.clientWidth,
  );
}

for (const lang of LANGUAGES) {
  const { home, services } = TEXT[lang];

  // Scenario: The offers are in the server HTML
  test(`${lang} offers are in the server HTML`, async ({ request }) => {
    const html = await (await request.get(`/?lang=${lang}`)).text();
    for (const text of [
      home.hero.titleLine1,
      home.hero.titleHighlight,
      home.hero.badge,
      home.offers.title,
    ]) {
      expect(html).toContain(text);
    }
    for (const offer of OFFERS) {
      expect(html).toContain(services.items[offer].name);
      expect(html).toContain(`href="/book?service=${offer}"`);
    }
  });

  for (const javaScriptEnabled of [true, false]) {
    test.describe(`${lang}, JavaScript ${javaScriptEnabled ? "on" : "off"}`, () => {
      test.use({ javaScriptEnabled });

      // Scenario: From an offer to booking
      for (const offer of OFFERS) {
        test(`books ${offer}`, async ({ page }) => {
          const { name } = services.items[offer];
          await page.goto(`/?lang=${lang}`);
          await page
            .getByRole("link", { name: `${home.bookCall} ${name}` })
            .click();
          await expect(page).toHaveURL(
            new RegExp(String.raw`/book\?service=${offer}$`),
          );
          await expect(page.locator('main a[aria-current="true"]')).toHaveText(
            name,
          );
        });
      }

      // Scenario: The small-screen menu without JavaScript
      test("opens the menu on a phone and follows a link", async ({ page }) => {
        await page.setViewportSize(PHONE);
        await page.goto(`/partners?lang=${lang}`);
        await menuButton(page).click();
        await menu(page)
          .getByRole("link", { name: TEXT[lang].common.nav.work })
          .click();
        await expect(page).toHaveURL(/\/#work$/);
        await expect(
          page.getByRole("heading", { name: home.work.title }),
        ).toBeInViewport();
      });
    });
  }

  // Scenario: The menu
  test(`${lang} menu bar on a desktop`, async ({ page }) => {
    await page.setViewportSize({ width: 1024, height: 800 });
    await page.goto(`/?lang=${lang}`);
    const { nav } = TEXT[lang].common;
    await expect(
      header(page).getByRole("navigation").getByRole("link"),
    ).toHaveText([
      nav.services,
      nav.work,
      nav.partners,
      nav.carousels,
      nav.blog,
      nav.about,
    ]);
    await expect(
      header(page).getByRole("link", { name: nav.bookCall }),
    ).toBeInViewport();
    await expect(menuButton(page)).toBeHidden();
    const { height } = (await header(page).boundingBox()) ?? { height: 0 };
    expect(height).toBeLessThan(HEADER_HEIGHT_LIMIT);
  });

  // Scenario: Small and large screens
  for (const width of WIDTHS) {
    test(`${lang} fits ${width} px`, async ({ page }) => {
      await page.emulateMedia({ reducedMotion: "reduce" });
      await page.setViewportSize({ width, height: 900 });
      await page.goto(`/?lang=${lang}`);
      expect(await sidewaysOverflow(page)).toBe(0);
      const clipped = await page
        .locator("a, h1, h2, h3, p, li, label")
        .evaluateAll((nodes) =>
          nodes
            .filter(
              (node) => node.checkVisibility() && !node.closest(".sr-only"),
            )
            .filter((node) => node.scrollWidth > node.clientWidth + 1)
            .filter((node) => getComputedStyle(node).display !== "inline")
            .map((node) => node.textContent),
        );
      expect(clipped).toEqual([]);
      if (SCREENSHOTS) {
        const portrait = page.getByRole("img", { name: "Pedro Marins" });
        await portrait.scrollIntoViewIfNeeded();
        await expect(portrait).toHaveJSProperty("complete", true);
        await page.evaluate(() => {
          window.scrollTo(0, 0);
        });
        await page.screenshot({
          path: `${SCREENSHOTS}/home-${lang}-${width}.png`,
          fullPage: true,
        });
      }
    });
  }

  // Scenario: The small-screen menu
  for (const width of [320, 375, 768]) {
    test(`${lang} menu opens and closes at ${width} px`, async ({ page }) => {
      const { nav } = TEXT[lang].common;
      await page.setViewportSize({ width, height: 667 });
      await page.goto(`/?lang=${lang}`);
      const book = header(page).getByRole("link", { name: nav.bookCall });
      const links = menu(page).getByRole("link");
      await expect(book).toBeInViewport({ ratio: 1 });
      await expect(links).toHaveCount(0);

      await menuButton(page).click();
      await expect(links).toHaveCount(6);
      await expect(links.last()).toBeInViewport({ ratio: 1 });
      await expect(book).toBeInViewport({ ratio: 1 });
      expect(await sidewaysOverflow(page)).toBe(0);
      if (SCREENSHOTS) {
        await page.waitForTimeout(300);
        await page.screenshot({
          path: `${SCREENSHOTS}/menu-${lang}-${width}.png`,
        });
      }

      await page.keyboard.press("Escape");
      await expect(links).toHaveCount(0);
      await expect(menuButton(page)).toBeFocused();

      await menuButton(page).click();
      await page.getByRole("heading", { level: 1 }).click({
        position: { x: 5, y: 5 },
        force: true,
      });
      await expect(book).toBeInViewport({ ratio: 1 });

      await page.goto(`/?lang=${lang}`);
      await menuButton(page).click();
      await links.filter({ hasText: nav.about }).click();
      await expect(links).toHaveCount(0);
      await expect(
        page.getByRole("heading", { name: TEXT[lang].home.about.title }),
      ).toBeInViewport();
    });
  }
}

// Scenario: Section links work from every public page
for (const from of PUBLIC_PAGES) {
  test(`the menu reaches the homepage sections from ${from}`, async ({
    page,
  }) => {
    for (const [label, id] of SECTIONS) {
      await page.goto(`${from}?lang=en`);
      await header(page)
        .getByRole("navigation")
        .getByRole("link", { name: en.common.nav[label] })
        .click();
      await expect(page).toHaveURL(new RegExp(`/#${id}$`));
      const title = page.locator(`#${id} h2`);
      await expect(title).toBeInViewport({ ratio: 1 });
      const bar = await header(page).boundingBox();
      await expect
        .poll(async () => (await title.boundingBox())?.y ?? 0)
        .toBeGreaterThanOrEqual(bar?.height ?? Number.POSITIVE_INFINITY);
    }
  });
}

// Scenario: Section links work from every public page
test("a section link works again after scrolling away", async ({ page }) => {
  await page.goto("/?lang=en");
  const link = header(page).getByRole("link", { name: "Services" });
  const title = page.locator("#services h2");
  await link.click();
  await expect(page).toHaveURL(/\/#services$/);
  await expect(title).toBeInViewport();
  await page.evaluate(() => {
    window.scrollTo(0, document.body.scrollHeight);
  });
  await expect(title).not.toBeInViewport();
  await link.click();
  await expect(title).toBeInViewport();
});

// Scenario: Every link has a target
for (const lang of LANGUAGES) {
  test(`every internal ${lang} link has a target`, async ({
    page,
    request,
  }) => {
    await page.goto(`/?lang=${lang}`);
    const hrefs = await page
      .locator('a[href^="/"], a[href^="#"]')
      .evaluateAll((links) => links.map((link) => link.getAttribute("href")));
    const own = new Set(hrefs.filter((href) => !href?.startsWith("/blog/")));
    expect(own.size).toBeGreaterThan(8);
    for (const href of own) {
      const { pathname, search, hash } = new URL(href ?? "", page.url());
      const response = await request.get(`${pathname}${search}`);
      expect(response.status(), href ?? "").toBe(200);
      if (hash) {
        await expect(page.locator(hash)).toHaveCount(1);
      }
    }
  });
}

// Scenario: The workflow can be paused
for (const javaScriptEnabled of [true, false]) {
  test.describe(`workflow, JavaScript ${javaScriptEnabled ? "on" : "off"}`, () => {
    test.use({ javaScriptEnabled });

    test("stops and starts again", async ({ page }) => {
      await page.goto("/?lang=en");
      const pause = page.getByRole("checkbox", {
        name: en.home.workflow.pause,
      });
      const steps = frames(page).locator("li");
      const looks = (): Promise<string[]> =>
        steps.evaluateAll((nodes) =>
          nodes.map((node) => getComputedStyle(node).opacity),
        );
      await expect(steps.first()).toHaveCSS("opacity", "1");
      await expect(steps.first()).toHaveCSS("animation-play-state", "running");

      await pause.check();
      await expect(steps.first()).toHaveCSS("animation-play-state", "paused");
      const still = await looks();
      await page.waitForTimeout(2000);
      expect(await looks()).toEqual(still);

      await pause.uncheck();
      await expect(steps.nth(1)).toHaveCSS("opacity", "1");
    });
  });
}

// Scenario: Reduced motion
test("is still with reduced motion", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?lang=en", { waitUntil: "networkidle" });
  expect(await playStates(page)).toEqual([]);
  expect(
    await page.evaluate(
      () =>
        document
          .getAnimations()
          .filter(({ playState }) => playState === "running").length,
    ),
  ).toBe(0);
  const [first, ...others] = Object.values(en.home.workflow.scenarios);
  for (const step of Object.values(first ?? {})) {
    await expect(frames(page).getByText(step)).toBeVisible();
  }
  for (const step of others.flatMap((scenario) => Object.values(scenario))) {
    await expect(frames(page).getByText(step)).toBeHidden();
  }
  await expect(
    page.getByRole("checkbox", { name: en.home.workflow.pause }),
  ).toBeHidden();
});

// Scenario: Headline first on small screens
for (const width of [375, 768]) {
  test(`the headline and buttons come first at ${width} px`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/?lang=pt");
    const buttons = await page.getByTestId("hero-actions").boundingBox();
    const heading = await page.getByTestId("hero-heading").boundingBox();
    const workflow = await page.getByTestId("hero-workflow").boundingBox();
    if (!buttons || !heading || !workflow) throw new Error("hero not visible");
    expect(heading.y).toBeLessThan(buttons.y);
    expect(buttons.y + buttons.height).toBeLessThan(workflow.y);
  });
}

// Scenario: Keyboard only
test("shows the focus on every control", async ({ page }) => {
  await page.goto("/?lang=en");
  await expect(page.locator("footer")).toBeVisible();
  const reached: string[] = [];
  for (let step = 0; step < MAX_TABS; step += 1) {
    await page.keyboard.press("Tab");
    const focused = page.locator(":focus");
    if ((await focused.count()) === 0) break;
    await expect(focused).toHaveCSS("outline-style", /solid|auto/);
    await expect(focused).toBeInViewport();
    reached.push((await focused.textContent()) ?? "");
    if (reached.at(-1) === "Instagram" && reached.includes("Privacy")) break;
  }
  for (const text of ["Services", "Book a call", "View on GitHub", "Privacy"]) {
    expect(reached).toContain(text);
  }
  expect(reached.at(-1)).toBe("Instagram");
});

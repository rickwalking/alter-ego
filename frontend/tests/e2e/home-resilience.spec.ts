/**
 * The homepage without JavaScript, without a backend and without motion.
 * Run: npm run test:e2e:resilience (backend-free, own production server).
 * Gherkin: tests/features/resilient-homepage-ae0671.feature
 */
import type { RequestListener, Server } from "node:http";
import { expect, test, type Locator, type Page } from "@playwright/test";
import {
  FAKE_POST_TITLES,
  neverReplies,
  repliesEmpty,
  repliesWithPosts,
  startFakeBackend,
  stopFakeBackend,
} from "./helpers/fake-backend";

const RENDER_BUDGET_MS = 3000;

let backend: Server | undefined;

async function useBackend(listener: RequestListener): Promise<void> {
  backend = await startFakeBackend(listener);
}

function latestPosts(page: Page): Locator {
  return page.getByTestId("latest-posts");
}

/** One landmark per section that does not depend on the backend. */
function staticSections(page: Page): Locator[] {
  return [
    page.getByTestId("hero-heading"),
    page.getByTestId("stats-carousels"),
    page.getByTestId("feature-secondary-0"),
    page.getByRole("heading", { level: 2 }).last(),
    page.locator("footer"),
  ];
}

/** Playwright's own visibility check ignores `opacity: 0`; this one does not. */
function isPainted(section: Locator): Promise<boolean> {
  return section.evaluate((element) =>
    element.checkVisibility({ opacityProperty: true }),
  );
}

async function expectPainted(sections: Locator[]): Promise<void> {
  for (const section of sections) {
    await expect(section).toHaveCount(1);
    expect(await isPainted(section), section.toString()).toBe(true);
  }
}

async function expectRenderedWithoutPosts(page: Page): Promise<void> {
  await page.goto("/", { timeout: RENDER_BUDGET_MS });
  await expect(page.locator("footer")).toBeVisible();
  await expect(latestPosts(page)).toHaveCount(0);
}

test.afterEach(async () => {
  if (backend) await stopFakeBackend(backend);
  backend = undefined;
});

test.describe("without JavaScript", () => {
  test.use({ javaScriptEnabled: false });

  // Scenario: JavaScript is disabled
  test("shows every section", async ({ page }) => {
    await useBackend(repliesWithPosts);
    await page.goto("/");

    await expectPainted([...staticSections(page), latestPosts(page)]);
  });
});

test.describe("without a working backend", () => {
  // Scenario: The backend never replies
  test("renders in time when the backend never replies", async ({ page }) => {
    await useBackend(neverReplies);
    await expectRenderedWithoutPosts(page);
  });

  // Scenario: The backend refuses connections
  test("renders in time when the backend refuses connections", async ({
    page,
  }) => {
    await expectRenderedWithoutPosts(page);
  });

  // Scenario: The feed has no posts
  test("leaves the posts section out when there are no posts", async ({
    page,
  }) => {
    await useBackend(repliesEmpty);
    await expectRenderedWithoutPosts(page);
  });
});

test.describe("with published posts", () => {
  test.beforeEach(() => useBackend(repliesWithPosts));

  // Scenario: The feed has posts
  test("shows the latest posts in feed order", async ({ page }) => {
    await page.goto("/");

    const links = latestPosts(page).getByRole("link");
    await expect(links).toHaveCount(FAKE_POST_TITLES.length);
    for (const [index, title] of FAKE_POST_TITLES.entries()) {
      await expect(links.nth(index)).toContainText(title);
    }
  });

  // Scenario: Sections below the fold animate in on scroll
  test("fades a section in when it is scrolled into view", async ({ page }) => {
    await page.goto("/");
    const section = latestPosts(page);
    await expect.poll(() => isPainted(section)).toBe(false);

    await section.scrollIntoViewIfNeeded();

    await expect.poll(() => isPainted(section)).toBe(true);
  });

  // Scenario: Reduced motion is on
  test("shows every section at once with reduced motion", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto("/", { waitUntil: "networkidle" });

    await expectPainted([...staticSections(page), latestPosts(page)]);
    const wrapper = latestPosts(page).locator("..");
    await expect(wrapper).toHaveCSS("transform", "none");
    await expect(wrapper).toHaveCSS("transition-duration", "0s");
  });
});

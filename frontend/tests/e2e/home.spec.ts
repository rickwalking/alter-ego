import { test, expect } from "@playwright/test";

test.describe("Home Page", () => {
  test("displays landing page with correct title", async ({ page }) => {
    await page.goto("/");

    await expect(page).toHaveTitle(/Alter Ego|Pedro Marins/);
    const heading = page.getByRole("heading", { level: 1 });
    await expect(heading).toContainText("I build AI into");
    await expect(heading).toContainText("your product");
  });

  test("homepage has no dashboard neon sidebar", async ({ page }) => {
    await page.goto("/");

    await expect(page.getByText("v2.0 · Neon Shell")).not.toBeVisible();
    await expect(
      page.getByRole("link", { name: "Knowledge" }),
    ).not.toBeVisible();
  });

  test("header blog link goes to public blog", async ({ page }) => {
    await page.goto("/");

    await page
      .getByRole("navigation")
      .getByRole("link", { name: "Blog" })
      .click();
    await expect(page).toHaveURL("/blog");
  });

  // Scenario: Navigate to booking from the main button
  test("the main button opens the booking page", async ({ page }) => {
    await page.goto("/");

    await page.getByRole("link", { name: "Book a call" }).click();
    await expect(page).toHaveURL("/book");
  });

  // Scenario: Navigate to chat from the second button
  test("the second button opens the chat", async ({ page }) => {
    await page.goto("/");
    await page
      .getByRole("link", { name: "Chat with my Alter-Ego", exact: true })
      .click();
    await expect(page).toHaveURL("/chat");
  });

  // Scenario: Homepage hero stacks on mobile with terminal first
  test("hero terminal appears above heading on mobile", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto("/");

    const terminal = page.getByText("alter-ego/session");
    const heading = page.getByRole("heading", { level: 1 });

    const terminalBox = await terminal.boundingBox();
    const headingBox = await heading.boundingBox();

    expect(terminalBox).not.toBeNull();
    expect(headingBox).not.toBeNull();
    if (terminalBox && headingBox) {
      expect(terminalBox.y).toBeLessThan(headingBox.y);
    }
  });

  // Scenario: Primary CTA has hover lift on desktop
  test("primary CTA lifts on hover at desktop width", async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto("/");

    const cta = page.getByTestId("cta-primary");
    await cta.hover();
    await expect(cta).toHaveCSS("transform", /matrix/);
  });

  // Scenario: Secondary feature card lifts on hover
  test("secondary feature card lifts on hover at desktop width", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto("/");

    const card = page.getByTestId("feature-secondary-0");
    await card.scrollIntoViewIfNeeded();
    await card.hover();
    await expect(card).toHaveCSS("transform", /matrix/);
  });

  // Scenario: Reduced motion disables hover transform
  test("primary CTA does not lift when reduced motion is preferred", async ({
    page,
  }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto("/");

    const cta = page.getByRole("link", { name: "Book a call" });
    await cta.hover();

    const transform = await cta.evaluate(
      (el) => window.getComputedStyle(el).transform,
    );
    expect(transform).toBe("none");
  });

  test("homepage navigation does not log console errors", async ({ page }) => {
    const errors: string[] = [];
    page.on("console", (msg) => {
      if (msg.type() === "error") {
        errors.push(msg.text());
      }
    });
    page.on("pageerror", (err) => {
      errors.push(err.message);
    });

    await page.goto("/");
    await page
      .getByRole("navigation")
      .getByRole("link", { name: "Chat" })
      .click();
    await expect(page).toHaveURL("/chat");
    await page.goto("/");
    await expect(page.getByTestId("hero-heading")).toBeVisible();

    expect(errors).toEqual([]);
  });
});

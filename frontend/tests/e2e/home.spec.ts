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

    await page.getByTestId("cta-primary").click();
    await expect(page).toHaveURL("/book");
  });

  // Scenario: Navigate to the services from the second button
  test("the second button shows the services", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("link", { name: "See the services" }).click();
    await expect(page).toHaveURL("/#services");
    await expect(
      page.getByRole("heading", { name: "How we can work together" }),
    ).toBeInViewport();
  });

  // Scenario: Homepage hero stacks on mobile with the headline first
  test("the headline appears above the workflow on mobile", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto("/");

    const heading = await page.getByRole("heading", { level: 1 }).boundingBox();
    const workflow = await page.getByTestId("hero-workflow").boundingBox();
    if (!heading || !workflow) throw new Error("the hero is not visible");
    expect(heading.y).toBeLessThan(workflow.y);
  });

  // Scenario: Primary CTA has hover lift on desktop
  test("primary CTA lifts on hover at desktop width", async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto("/");

    const cta = page.getByTestId("cta-primary");
    await cta.hover();
    await expect(cta).toHaveCSS("transform", /matrix/);
  });

  // Scenario: The agencies card lifts on hover
  test("the agencies card lifts on hover at desktop width", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto("/");

    const card = page.getByTestId("agencies-card");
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

    const cta = page.getByTestId("cta-primary");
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
      .getByRole("link", { name: "Partners" })
      .click();
    await expect(page).toHaveURL("/partners");
    await page.goto("/");
    await expect(page.getByTestId("hero-heading")).toBeVisible();

    expect(errors).toEqual([]);
  });
});

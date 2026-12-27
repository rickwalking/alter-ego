/**
 * The presentation, from a topic to the downloaded files, on a company studio.
 * Run: npm run test:e2e:company with REHEARSAL_URL, REHEARSAL_EMAIL,
 * REHEARSAL_PASSWORD and, for another subject, REHEARSAL_TOPIC. Add
 * `-- --repeat-each 2` to walk it twice.
 * Gherkin: tests/features/beta-rehearsal-ae0659.feature
 */
import { readFile } from "node:fs/promises";
import { expect, test, type Locator, type Page } from "@playwright/test";
import JSZip from "jszip";

const TOPIC =
  process.env.REHEARSAL_TOPIC ??
  "Em quanto tempo a seguradora precisa pagar depois do aviso";
const STEP_TIMEOUT_MS = 20 * 60_000;
const DOWNLOAD_TIMEOUT_MS = 2 * 60_000;
const MIN_PDF_BYTES = 100_000;
const SLIDES = 8;
const REFRESH_TIMEOUT_MS = 20_000;
const MAX_FIXES = 3;
const STEPS = [
  "research",
  "outline",
  "content",
  "design",
  "images",
  "final review",
];

function required(name: string): string {
  const value = process.env[name];
  if (!value) {
    throw new Error(`${name} is not set`);
  }
  return value;
}

async function signIn(page: Page): Promise<void> {
  await page.goto("/login");
  await page.locator("input[type=email]").fill(required("REHEARSAL_EMAIL"));
  await page
    .locator("input[type=password]")
    .fill(required("REHEARSAL_PASSWORD"));
  await page.locator("button[type=submit]").click();
  await expect(page).not.toHaveURL(/\/login/);
}

async function createCarousel(page: Page): Promise<string> {
  await page.goto("/dashboard/create");
  await page.getByRole("textbox", { name: "Tema" }).fill(TOPIC);
  await page.getByRole("button", { name: "Criar carrossel" }).click();
  await page.waitForURL(/\/dashboard\/create\/[\w-]{36}/);
  await page.getByRole("button", { name: "Continuar sem materiais" }).click();
  return new URL(page.url()).pathname;
}

/**
 * Wait for a step to be approvable. A slide held by the voice check is fixed with
 * the button, as the presenter does; a fix is a few minutes of model work.
 */
async function waitForApproval(page: Page, approve: Locator): Promise<void> {
  const fix = page.getByRole("button", {
    name: "Corrigir problemas automaticamente",
  });
  const held = page.getByText(/correspondência de voz/);
  for (let fixes = 0; fixes < MAX_FIXES; fixes += 1) {
    await expect(async () => {
      expect((await approve.isEnabled()) || (await held.isVisible())).toBe(
        true,
      );
    }).toPass({ timeout: STEP_TIMEOUT_MS });
    if (await approve.isEnabled()) {
      return;
    }
    const answer = page.waitForResponse(
      (response) => response.url().endsWith("/repair"),
      { timeout: STEP_TIMEOUT_MS },
    );
    await fix.click();
    expect((await answer).ok()).toBe(true);
    await held
      .waitFor({ state: "hidden", timeout: REFRESH_TIMEOUT_MS })
      .catch(() => undefined);
  }
  await expect(approve).toBeEnabled();
}

/** Approve every step as it becomes ready, without ever reloading the page. */
async function approveEveryStep(page: Page): Promise<void> {
  const approve = page.getByRole("button", { name: /^Aprovar/ }).first();
  for (const step of STEPS) {
    await test.step(step, async () => {
      await waitForApproval(page, approve);
      const answer = page.waitForResponse(
        (response) =>
          response.request().method() === "POST" &&
          response.url().includes("/workflow"),
      );
      await approve.click();
      expect((await answer).ok()).toBe(true);
      await expect(approve).not.toBeEnabled();
    });
  }
}

async function download(page: Page, name: RegExp): Promise<Buffer> {
  const control = page
    .getByRole("button", { name })
    .or(page.getByRole("link", { name }));
  const [file] = await Promise.all([
    page.waitForEvent("download", { timeout: DOWNLOAD_TIMEOUT_MS }),
    control.first().click({ timeout: DOWNLOAD_TIMEOUT_MS }),
  ]);
  return readFile(await file.path());
}

test("a topic becomes files in both languages, and nothing is published", async ({
  page,
}) => {
  await signIn(page);
  const carousel = await createCarousel(page);
  await approveEveryStep(page);

  await page.goto(`${carousel}?step=review`);
  await expect(
    page.getByText(/A publicação está desligada neste perfil/),
  ).toBeVisible();
  await expect(page.getByRole("button", { name: /Publicar/ })).toHaveCount(0);
  for (const [language, pdfName] of [
    ["pt", /PDF em português/],
    ["en", /PDF em inglês/],
  ] as const) {
    await page.getByRole("button", { name: language, exact: true }).click();
    const zip = await JSZip.loadAsync(await download(page, /Baixar imagens/));
    const images = Object.keys(zip.files).filter((name) =>
      name.endsWith(".jpg"),
    );
    expect(images).toHaveLength(SLIDES);
    const pdf = await download(page, pdfName);
    expect(pdf.subarray(0, 4).toString()).toBe("%PDF");
    expect(pdf.length).toBeGreaterThan(MIN_PDF_BYTES);
  }
});

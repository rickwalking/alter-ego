/**
 * The presentation, from a topic to the downloaded files, on a company studio.
 * Run: npm run test:e2e:company with REHEARSAL_URL, REHEARSAL_EMAIL,
 * REHEARSAL_PASSWORD and, for another subject, REHEARSAL_TOPIC. Add
 * `-- --repeat-each 2` to walk it twice.
 * Gherkin: tests/features/beta-rehearsal-ae0659.feature
 */
import { readFile } from "node:fs/promises";
import { expect, test, type Page } from "@playwright/test";
import JSZip from "jszip";

const TOPIC =
  process.env.REHEARSAL_TOPIC ??
  "Em quanto tempo a seguradora precisa pagar depois do aviso";
const STEP_TIMEOUT_MS = 20 * 60_000;
const DOWNLOAD_TIMEOUT_MS = 2 * 60_000;
const MIN_PDF_BYTES = 100_000;
const SLIDES = 8;
const STEPS = ["research", "outline", "content", "images", "final review"];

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

/** Approve every step as it becomes ready, without ever reloading the page. */
async function approveEveryStep(page: Page): Promise<void> {
  const approve = page.getByRole("button", { name: /^Aprovar/ }).first();
  for (const step of STEPS) {
    await test.step(step, async () => {
      await expect(approve).toBeEnabled({ timeout: STEP_TIMEOUT_MS });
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
    control.first().click(),
  ]);
  return readFile(await file.path());
}

test("a topic becomes files in both languages, and nothing is published", async ({
  page,
}) => {
  await signIn(page);
  const carousel = await createCarousel(page);
  await approveEveryStep(page);

  await page.goto(`${carousel}/publish`);
  await expect(
    page.getByText("A publicação está desligada neste perfil"),
  ).toBeVisible();
  await expect(page.getByRole("button", { name: /Publicar/ })).toHaveCount(0);
  for (const language of ["PT", "EN"]) {
    await page.getByRole("tab", { name: language, exact: true }).click();
    const zip = await JSZip.loadAsync(await download(page, /Baixar imagens/));
    const images = Object.keys(zip.files).filter((name) =>
      name.endsWith(".jpg"),
    );
    expect(images).toHaveLength(SLIDES);
    const pdf = await download(page, /Baixar PDF/);
    expect(pdf.subarray(0, 4).toString()).toBe("%PDF");
    expect(pdf.length).toBeGreaterThan(MIN_PDF_BYTES);
  }
});

/**
 * The booking link and the services question on the public chat, in both
 * languages, with an answer, without an answer and without JavaScript.
 * Run: npm run test:e2e:resilience (backend-free, own production servers).
 * Gherkin: tests/features/chat-services-ae0676.feature
 */
import { expect, test, type Page } from "@playwright/test";
import en from "../../src/i18n/locales/en.json" with { type: "json" };
import pt from "../../src/i18n/locales/pt.json" with { type: "json" };

const SCREENSHOTS = process.env.CHAT_SCREENSHOT_DIR;
const TEXT = { en, pt };
const LANGUAGES = ["en", "pt"] as const;
const SCREENS = [
  { width: 375, height: 667 },
  { width: 768, height: 1024 },
  { width: 1440, height: 900 },
];
const SHORT_SCREEN = { width: 667, height: 375 };
const LONG_ANSWER = Array.from({ length: 60 }, (_, i) => `Line ${i}.`).join(
  "\n\n",
);
const ANSWER = "From $5,000 per sprint. [Book it](/book?service=sprint)";

type Language = (typeof LANGUAGES)[number];

async function openChat(page: Page, lang: Language): Promise<void> {
  await page.context().addCookies([
    {
      name: "locale",
      value: lang,
      url: test.info().project.use.baseURL ?? "",
    },
  ]);
  await page.goto("/chat");
}

function sse(event: string, data: object): string {
  return `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;
}

/** The backend answers every message with `answer`, or fails when it is null. */
async function backendAnswers(page: Page, answer: string | null) {
  const asked: string[] = [];
  await page.route("**/api/**", async (route) => {
    const { pathname } = new URL(route.request().url());
    if (!pathname.includes("/conversations")) {
      await route.fulfill({ status: 404 });
      return;
    }
    const body = route.request().postDataJSON() as { content?: string } | null;
    if (body?.content === undefined) {
      const at = "2026-12-23T12:00:00Z";
      await route.fulfill({
        status: 201,
        json: {
          id: "aa11bb22-0000-4000-8000-000000000001",
          title: null,
          metadata: {},
          created_at: at,
          updated_at: at,
        },
      });
      return;
    }
    asked.push(body.content);
    if (answer === null) {
      await route.fulfill({ status: 503, json: { detail: "unavailable" } });
      return;
    }
    await route.fulfill({
      status: 200,
      contentType: "text/event-stream",
      body:
        sse("token", { content: answer }) +
        sse("complete", { content: answer }),
    });
  });
  return asked;
}

async function expectBookingLink(page: Page, lang: Language): Promise<void> {
  const link = page.locator("main").getByRole("link", {
    name: TEXT[lang].booking.title,
    exact: true,
  });
  await expect(link).toBeInViewport({ ratio: 1 });
  await link.click();
  await expect(page).toHaveURL(/\/book$/);
}

async function expectNoSidewaysScroll(page: Page): Promise<void> {
  const overflow = await page.evaluate(
    () =>
      document.documentElement.scrollWidth -
      document.documentElement.clientWidth,
  );
  expect(overflow).toBe(0);
}

async function screenshot(page: Page, name: string): Promise<void> {
  if (!SCREENSHOTS) return;
  await page.screenshot({ path: `${SCREENSHOTS}/chat-${name}.png` });
}

for (const lang of LANGUAGES) {
  const { chat } = TEXT[lang];
  const ask = (page: Page) =>
    page.getByRole("button", { name: chat.empty.services });

  for (const screen of SCREENS) {
    test.describe(`${lang}, ${screen.width} px`, () => {
      test.use({ viewport: screen });

      // Scenario: The booking link is always visible
      test("an empty chat shows the link and the question", async ({
        page,
      }) => {
        await openChat(page, lang);
        await expect(ask(page)).toBeInViewport({ ratio: 1 });
        await expect(
          page.getByRole("heading", { name: chat.empty.title }),
        ).toBeInViewport({ ratio: 1 });
        await expectNoSidewaysScroll(page);
        await screenshot(page, `${lang}-${screen.width}`);
        await expectBookingLink(page, lang);
      });

      // Scenario: The booking link is always visible
      test("a long conversation keeps the link", async ({ page }) => {
        await backendAnswers(page, LONG_ANSWER);
        await openChat(page, lang);
        await ask(page).click();
        await expect(page.getByText("Line 59.")).toBeInViewport();
        await expectNoSidewaysScroll(page);
        await expectBookingLink(page, lang);
      });

      // Scenario: The AI is unavailable
      test("a failed answer keeps the link", async ({ page }) => {
        const asked = await backendAnswers(page, null);
        await openChat(page, lang);
        await ask(page).click();
        await expect(page.getByText(chat.errors.generic)).toBeVisible();
        expect(asked).toEqual([chat.empty.services]);
        await expectNoSidewaysScroll(page);
        await screenshot(page, `${lang}-${screen.width}-unavailable`);
        await expectBookingLink(page, lang);
      });
    });
  }

  // Scenario: Ask about the services in one tap
  test(`${lang}: the question is sent and the answer links to the service`, async ({
    page,
  }) => {
    const asked = await backendAnswers(page, ANSWER);
    await openChat(page, lang);
    await ask(page).click();
    await page.getByRole("link", { name: "Book it" }).click();
    await expect(page).toHaveURL(/\/book\?service=sprint$/);
    expect(asked).toEqual([chat.empty.services]);
  });
}

// Scenario: The booking link is always visible
test.describe("on a phone held sideways", () => {
  test.use({ viewport: SHORT_SCREEN });
  test("the link is visible", async ({ page }) => {
    await openChat(page, "pt");
    await expectBookingLink(page, "pt");
  });
});

// Scenario: The AI is unavailable
test.describe("without JavaScript", () => {
  test.use({ javaScriptEnabled: false });
  test("the link works", async ({ page }) => {
    await openChat(page, "en");
    await expectBookingLink(page, "en");
  });
});

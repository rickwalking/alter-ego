import { expect, test, type Page } from "@playwright/test";

export const LANGUAGES = ["en", "pt"] as const;

export type Language = (typeof LANGUAGES)[number];

/** The public chat in a language. */
export async function openChat(page: Page, lang: Language): Promise<void> {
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

/**
 * The backend answers every message with `answer`, and `callTimes` when given,
 * or fails when the answer is null.
 */
export async function backendAnswers(
  page: Page,
  answer: string | null,
  callTimes?: object,
): Promise<string[]> {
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
        (callTimes ? sse("call_times", callTimes) : "") +
        sse("complete", { content: answer }),
    });
  });
  return asked;
}

export async function expectNoSidewaysScroll(page: Page): Promise<void> {
  const overflow = await page.evaluate(
    () =>
      document.documentElement.scrollWidth -
      document.documentElement.clientWidth,
  );
  expect(overflow).toBe(0);
}

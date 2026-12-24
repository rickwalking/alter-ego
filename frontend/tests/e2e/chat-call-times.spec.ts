/**
 * Open call times on the public chat, in both languages and two time zones.
 * Cal.com is never reached: its pages are answered by the test.
 * Run: npm run test:e2e:resilience (backend-free, own production servers).
 * Gherkin: tests/features/chat-call-times-ae0686.feature
 */
import { expect, test } from "@playwright/test";
import en from "../../src/i18n/locales/en.json" with { type: "json" };
import pt from "../../src/i18n/locales/pt.json" with { type: "json" };
import {
  backendAnswers,
  expectNoSidewaysScroll,
  LANGUAGES,
  openChat,
} from "./helpers/chat-page";

const SCREENSHOTS = process.env.CHAT_SCREENSHOT_DIR;
const TEXT = { en, pt };
const SCHEDULER = "https://cal.com/example/intro?service=sprint";
const HALF_HOUR_MS = 30 * 60_000;
const CALL_TIMES = {
  url: SCHEDULER,
  starts: ["2027-01-11", "2027-01-12", "2027-01-13", "2027-01-14"].flatMap(
    (day) =>
      Array.from({ length: 16 }, (_, i) =>
        new Date(
          Date.parse(`${day}T12:00:00Z`) + i * HALF_HOUR_MS,
        ).toISOString(),
      ),
  ),
};
const ANSWER = {
  en: "The open times are below. Pick one and confirm it on Cal.com, that's when the call is booked. [Book a call](/book?service=sprint)",
  pt: "Os horários livres estão aqui embaixo. A conversa só fica marcada quando você confirma no Cal.com. [Agendar uma conversa](/book?service=sprint)",
};
const QUESTION = {
  en: "We want a prototype. Can we have a call?",
  pt: "Queremos um protótipo. Dá para marcar uma conversa?",
};
const VISITOR = {
  en: {
    timezoneId: "America/New_York",
    day: "Monday, January 11",
    times: ["7:00 AM", "9:30 AM", "12:00 PM", "2:30 PM"],
  },
  pt: {
    timezoneId: "America/Sao_Paulo",
    day: "segunda-feira, 11 de janeiro",
    times: ["9:00", "11:30", "14:00", "16:30"],
  },
};
const SCREENS = [
  { width: 375, height: 812 },
  { width: 1440, height: 900 },
];

for (const lang of LANGUAGES) {
  const { chat } = TEXT[lang];
  const { timezoneId, day, times } = VISITOR[lang];
  for (const viewport of SCREENS) {
    test.describe(`${lang}, ${viewport.width} px`, () => {
      test.use({ viewport, timezoneId });

      // Scenario: The times are shown under the answer
      // Scenario: Times in the visitor's time zone and language
      // Scenario: Pick a time
      test("the times are links to the form", async ({ page, context }) => {
        await context.route("https://cal.com/**", (route) =>
          route.fulfill({ contentType: "text/html", body: "Cal.com" }),
        );
        await backendAnswers(page, ANSWER[lang], CALL_TIMES);
        await openChat(page, lang);
        await page.getByLabel(chat.input.label).fill(QUESTION[lang]);
        await page.getByRole("button", { name: chat.input.send }).click();

        const box = page.getByRole("region", { name: chat.callTimes.title });
        await expect(
          box.getByRole("list", { name: day }).getByRole("link"),
        ).toHaveText(times);
        await expect(
          box.getByRole("link", { name: chat.callTimes.more }),
        ).toBeInViewport();
        await expectNoSidewaysScroll(page);
        if (SCREENSHOTS) {
          const name = `${SCREENSHOTS}/chat-times-${lang}-${viewport.width}`;
          await page.screenshot({ path: `${name}.png` });
          await page.setViewportSize({ width: viewport.width, height: 1400 });
          await box.screenshot({ path: `${name}-box.png` });
          await page.setViewportSize(viewport);
        }

        const opened = context.waitForEvent("page");
        await box.getByRole("link", { name: day }).first().click();
        const form = await opened;
        await expect(form).toHaveURL(
          `${SCHEDULER}&slot=2027-01-11T12%3A00%3A00.000Z`,
        );
        await expect(box).toBeVisible();
      });
    });
  }

  // Scenario: An answer without times
  test(`${lang}: an answer without times shows none`, async ({ page }) => {
    await backendAnswers(page, "[/book](/book)");
    await openChat(page, lang);
    await page.getByLabel(chat.input.label).fill(QUESTION[lang]);
    await page.getByRole("button", { name: chat.input.send }).click();
    await expect(
      page.getByRole("log").getByRole("link", { name: "/book" }),
    ).toBeVisible();
    await expect(
      page.getByRole("region", { name: chat.callTimes.title }),
    ).toHaveCount(0);
  });
}

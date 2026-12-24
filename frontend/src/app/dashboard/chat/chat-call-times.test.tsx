/** Gherkin: tests/features/chat-call-times-ae0686.feature */
import { render, screen, within } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import * as callTimes from "@/lib/call-times";
import { ChatMessageRow } from "./chat-message-row";

vi.mock("next-intl", async (importOriginal) => importOriginal());

const TEXT = { en, pt };
const CALL_TIMES = {
  url: "https://cal.com/someone/intro?service=sprint",
  starts: ["2026-12-28T12:00:00.000Z", "2026-12-29T17:30:00.000Z"],
};

function show(locale: "en" | "pt", withTimes = true): void {
  render(
    <NextIntlClientProvider locale={locale} messages={TEXT[locale]}>
      <ChatMessageRow
        msg={{
          role: "assistant",
          text: "Below.",
          time: "10:00",
          callTimes: withTimes ? CALL_TIMES : undefined,
        }}
      />
    </NextIntlClientProvider>,
  );
}

beforeEach(() => {
  vi.spyOn(callTimes, "visitorTimeZone").mockReturnValue("America/Sao_Paulo");
});
afterEach(() => vi.restoreAllMocks());

describe("the open call times under an answer", () => {
  // Scenario: Times in the visitor's time zone and language
  it.each([
    {
      locale: "en",
      day: "Monday, December 28",
      time: /^9:00\sAM$/,
      zone: "In your time zone: America/Sao Paulo.",
    },
    {
      locale: "pt",
      day: "segunda-feira, 28 de dezembro",
      time: /^9:00$/,
      zone: "No seu fuso horário: America/Sao Paulo.",
    },
  ] as const)("are written in $locale", ({ locale, day, time, zone }) => {
    show(locale);
    const box = screen.getByRole("region", {
      name: TEXT[locale].chat.callTimes.title,
    });
    const first = within(within(box).getByRole("list", { name: day }));
    expect(first.getByRole("link")).toHaveTextContent(time);
    expect(within(box).getByText(zone)).toBeVisible();
  });

  // Scenario: Pick a time
  it("open the form in a new tab and say what books the call", () => {
    show("en");
    const link = screen.getByRole("link", {
      name: /^Monday, December 28, 9:00\sAM, opens Cal\.com in a new tab$/,
    });
    expect(link).toHaveAttribute(
      "href",
      `${CALL_TIMES.url}&slot=2026-12-28T12%3A00%3A00.000Z`,
    );
    expect(link).toHaveAttribute("target", "_blank");
    expect(link).toHaveAttribute("rel", "noopener noreferrer");
    expect(screen.getByText(en.chat.callTimes.note)).toBeVisible();
  });

  // Scenario: No time suits the visitor
  it("offer the calendar with the service", () => {
    show("pt");
    const more = screen.getByRole("link", { name: pt.chat.callTimes.more });
    expect(more).toHaveAttribute("href", CALL_TIMES.url);
    expect(more).toHaveAttribute("target", "_blank");
  });

  // Scenario: An answer without times
  it("are absent from an answer without them", () => {
    show("en", false);
    expect(screen.getByText("Below.")).toBeVisible();
    expect(screen.queryByRole("region")).toBeNull();
    expect(screen.queryByRole("link")).toBeNull();
  });
});

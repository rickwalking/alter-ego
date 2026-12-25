/** Gherkin: tests/features/chat-call-times-ae0686.feature */
import { describe, expect, it } from "vitest";
import { nextCallDays, visitorTimeZone } from "./call-times";

const URL_WITH_SERVICE = "https://cal.com/someone/intro?service=sprint";

function halfHours(day: string, count: number): string[] {
  const first = Date.parse(`${day}T12:00:00.000Z`);
  return Array.from({ length: count }, (_, i) =>
    new Date(first + i * 30 * 60_000).toISOString(),
  );
}

function days(starts: string[], locale = "en", zone = "UTC") {
  return nextCallDays({ url: URL_WITH_SERVICE, starts }, locale, zone);
}

/** The labels without the no-break spaces Intl may use. */
function clock(starts: string[], locale: string, zone: string): string[] {
  return days(starts, locale, zone).flatMap(({ label, times }) =>
    times.map((time) => `${label} ${time.label}`.replaceAll(/\s/g, " ")),
  );
}

describe("nextCallDays", () => {
  // Scenario: Times in the visitor's time zone and language
  it.each([
    ["en", "America/New_York", "Monday, December 28 7:00 AM"],
    ["pt", "America/Sao_Paulo", "segunda-feira, 28 de dezembro 9:00"],
    ["pt", "Asia/Tokyo", "segunda-feira, 28 de dezembro 21:00"],
  ])("writes a time in %s for %s", (locale, zone, expected) => {
    expect(clock(["2026-12-28T12:00:00.000Z"], locale, zone)).toEqual([
      expected,
    ]);
  });

  // Scenario: Times in the visitor's time zone and language
  it("groups the times by the visitor's day, not by the UTC day", () => {
    const starts = ["2026-12-28T19:30:00.000Z", "2026-12-28T20:30:00.000Z"];
    expect(clock(starts, "en", "Asia/Dubai")).toEqual([
      "Monday, December 28 11:30 PM",
      "Tuesday, December 29 12:30 AM",
    ]);
  });

  // Scenario: The times are shown under the answer
  it("shows four times a day, from the first to the last, on three days", () => {
    const starts = ["28", "29", "30", "31"].flatMap((day) =>
      halfHours(`2026-12-${day}`, 16),
    );
    const shown = days(starts);
    expect(shown.map(({ times }) => times.length)).toEqual([4, 4, 4]);
    expect(shown[0]?.times.map(({ start }) => start.slice(11, 16))).toEqual([
      "12:00",
      "14:30",
      "17:00",
      "19:30",
    ]);
    expect(shown[2]?.label).toBe("Wednesday, December 30");
  });

  // Scenario: The times are shown under the answer
  it.each([1, 4])("shows all of %i times", (count) => {
    const starts = halfHours("2026-12-28", count);
    expect(days(starts)[0]?.times.map(({ start }) => start)).toEqual(starts);
  });

  // Scenario: Pick a time
  it("links to the form with the time and the service", () => {
    const [day] = days(["2026-12-28T12:00:00.000Z"]);
    const link = new URL(day?.times[0]?.href ?? "");
    expect(link.origin + link.pathname).toBe("https://cal.com/someone/intro");
    expect(Object.fromEntries(link.searchParams)).toEqual({
      service: "sprint",
      slot: "2026-12-28T12:00:00.000Z",
    });
  });
});

// Scenario: Times in the visitor's time zone and language
it("uses the time zone of the browser", () => {
  expect(visitorTimeZone()).toBe(
    new Intl.DateTimeFormat().resolvedOptions().timeZone,
  );
});

import { describe, expect, it } from "vitest";
import { brasiliaToIso, formatScheduledAt } from "./schedule-time";

/** Gherkin: tests/features/instagram-schedule-from-publish-page-ae0643.feature. */

describe("schedule time (AE-0643)", () => {
  /** Scenario: Schedule another time */
  it("turns a Brasília wall time into its UTC moment", () => {
    expect(brasiliaToIso("2026-12-10", "18:00")).toBe(
      "2026-12-10T21:00:00.000Z",
    );
  });

  /** Scenario: Schedule another time */
  it("crosses midnight in UTC", () => {
    expect(brasiliaToIso("2026-12-31", "22:30")).toBe(
      "2027-01-01T01:30:00.000Z",
    );
  });

  /** Scenario: Schedule another time */
  it.each([
    ["", "18:00"],
    ["2026-12-10", ""],
    ["2026-13-40", "18:00"],
  ])("refuses a missing or invalid date/time (%s %s)", (date, time) => {
    expect(brasiliaToIso(date, time)).toBeNull();
  });

  /** Scenario: A scheduled carousel shows its time */
  it("formats the moment in Brasília time", () => {
    const text = formatScheduledAt("2026-12-10T21:00:00Z", "pt-BR");
    expect(text).toContain("10/12");
    expect(text).toContain("18:00");
  });
});

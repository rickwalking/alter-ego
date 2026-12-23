import { describe, expect, it } from "vitest";

import { contrast } from "@/test/theme-colors";
import { CALENDAR_COLORS } from "./constants";

describe("calendar dim text", () => {
  // Scenario: Calendar dim text meets WCAG AA contrast
  it.each([
    ["header", "#06121c"],
    ["card", CALENDAR_COLORS.card],
  ])("is at least 4.5:1 on the %s background", (_, background) => {
    expect(contrast(CALENDAR_COLORS.tD, [background])).toBeGreaterThanOrEqual(
      4.5,
    );
  });
});

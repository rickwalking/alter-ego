import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { NEON_BG_HEADER } from "@/constants/neon";

/** Gherkin: tests/features/review-labels-ae0715.feature. */

const CSS = readFileSync(join(process.cwd(), "src/app/globals.css"), "utf8");
const COMPANY_THEME = /html\[data-theme="neutral"\] \{([^}]*)\}/.exec(CSS)?.[1];

describe("the top bar", () => {
  /** Scenario: The top bar of a company hides what scrolls under it */
  it("is solid for a company and see-through in the personal studio", () => {
    expect(COMPANY_THEME).toContain("--alpha-header: 1;");
    expect(CSS.match(/--alpha-header:/g)).toHaveLength(1);
    expect(NEON_BG_HEADER).toBe(
      "rgb(var(--rgb-ground) / var(--alpha-header, 0.6))",
    );
  });
});

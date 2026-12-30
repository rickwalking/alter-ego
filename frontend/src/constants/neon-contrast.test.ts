import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

import { BADGE_COLORS, type NeonBadgeVariant } from "@/schemas/neon-badge";
import { contrast, parseColor, resolveColor } from "@/test/theme-colors";
import * as neon from "./neon";

const { BG_CARD, BG_DEEP, BG_SIDEBAR, TEXT_DIM, TEXT_MUTED, withAlpha } = neon;
const WCAG_AA_BODY_TEXT = 4.5;
const THEMES = ["neon", "neutral", "neutral-dark"] as const;
const COMPANY_THEMES = ["neutral", "neutral-dark"] as const;

describe("dim text contrast", () => {
  // Scenario: Dim text meets WCAG AA contrast
  it.each([
    ["page", BG_DEEP],
    ["card", BG_CARD],
    ["sidebar", BG_SIDEBAR],
  ])("is at least 4.5:1 on the %s background", (_, background) => {
    for (const theme of THEMES) {
      expect(contrast(TEXT_DIM, [background], theme)).toBeGreaterThanOrEqual(
        WCAG_AA_BODY_TEXT,
      );
    }
  });

  // Scenario: Dim text meets WCAG AA contrast
  it("is the same colour in the CSS theme", () => {
    const css = readFileSync(
      join(process.cwd(), "src/app/globals.css"),
      "utf8",
    );
    const start = css.indexOf("--color-text-dim:");
    const value = css.slice(
      css.indexOf(":", start) + 1,
      css.indexOf(";", start),
    );
    expect(parseColor(value.trim())).toEqual(parseColor(TEXT_DIM));
  });
});

describe("personal studio colors", () => {
  // Scenario: Personal deployment looks the same
  it.each([
    ["NEON_CYAN", "#00d4ff"],
    ["NEON_MAGENTA", "#ff2770"],
    ["NEON_TEAL", "#0ac5a8"],
    ["NEON_AMBER", "#f59e0b"],
    ["NEON_GREEN", "#22c55e"],
    ["NEON_RED", "#ef4444"],
    ["NEON_PURPLE", "#a855f7"],
    ["BG_DEEP", "#060a12"],
    ["BG_SURFACE", "#0a0f1e"],
    ["BG_CARD", "#0d1324"],
    ["BG_ELEVATED", "#111a30"],
    ["BG_SIDEBAR", "#080c18"],
    ["TEXT", "rgba(255,255,255,0.88)"],
    ["TEXT_MUTED", "rgba(255,255,255,0.55)"],
    ["TEXT_DIM", "rgba(255,255,255,0.5)"],
  ])("keeps %s at %s", (name, before) => {
    const token = (neon as Readonly<Record<string, unknown>>)[name];
    expect(parseColor(String(token))).toEqual(parseColor(before));
  });

  it("makes a color translucent without changing it", () => {
    expect(resolveColor(withAlpha(neon.NEON_CYAN, 0.12))).toBe(
      "rgb(0 212 255 / 0.12)",
    );
  });
});

describe.each(COMPANY_THEMES)("company studio colors, %s", (theme) => {
  // Scenario: Everything stays readable in dark
  it.each(Object.keys(BADGE_COLORS) as NeonBadgeVariant[])(
    "keeps the %s badge readable",
    (variant) => {
      const { text, bg } = BADGE_COLORS[variant];
      expect(contrast(text, [BG_CARD, bg], theme)).toBeGreaterThanOrEqual(
        WCAG_AA_BODY_TEXT,
      );
    },
  );

  it("keeps text on the action and danger colors readable", () => {
    for (const background of [neon.NEON_CYAN, neon.NEON_RED]) {
      expect(
        contrast("var(--color-primary-foreground)", [background], theme),
      ).toBeGreaterThanOrEqual(WCAG_AA_BODY_TEXT);
    }
  });

  it("keeps muted text readable on a selected row", () => {
    expect(
      contrast(TEXT_MUTED, [neon.BG_ELEVATED], theme),
    ).toBeGreaterThanOrEqual(WCAG_AA_BODY_TEXT);
  });

  it.each(["warning", "info", "destructive"])(
    "keeps the text on a %s mark readable",
    (name) => {
      const mark = `rgb(var(--rgb-${name === "destructive" ? "red" : "amber"}) / 0.2)`;
      expect(
        contrast(`var(--color-${name}-foreground)`, [BG_CARD, mark], theme),
      ).toBeGreaterThanOrEqual(WCAG_AA_BODY_TEXT);
    },
  );
});

describe("the two dark blocks", () => {
  // Scenario: The studio follows the device
  it("hold the same values", () => {
    const css = readFileSync(
      join(process.cwd(), "src/app/globals.css"),
      "utf8",
    );
    const values = (choice: string): string[] => {
      const block = css.split(`[data-appearance="${choice}"] {`)[1] ?? "";
      return block
        .slice(0, block.indexOf("}"))
        .split("\n")
        .map((line) => line.trim())
        .filter(Boolean);
    };
    expect(values("dark").length).toBeGreaterThan(10);
    expect(values("system")).toEqual(values("dark"));
  });
});
